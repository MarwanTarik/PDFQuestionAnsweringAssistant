import logging
import os
import uuid
import PyPDF2
import docx
from google import genai
from langchain_text_splitters import RecursiveCharacterTextSplitter
from qdrant_client import QdrantClient
from src.repositories.qdrant.vector_document_repository import VectorDocumentRepository
import tempfile
from pathlib import Path
from src.services.documents.storage_service import StorageService

logger = logging.getLogger(__name__)

class DocumentsProcessorService:
    def __init__(self, collection_name: str, gemini_client: genai.Client, qdrant_client: QdrantClient):
        self.gemini_client = gemini_client
        self.qdrant_client = qdrant_client
        self.document_repository = VectorDocumentRepository(qdrant_client, collection_name)


    def process_and_upsert(self, object_name: str, source_metadata: dict):
        storage_service = StorageService()
        ext = Path(object_name).suffix.lower()

        logger.info(f"Processing document process_and_upsert for '{object_name}'")
        with tempfile.TemporaryDirectory() as temp_dir:
            temp_file_path = Path(temp_dir) / f"temp_doc{ext}"
            
            try:
                storage_service.download_file(object_name=object_name, local_path=str(temp_file_path))
            except Exception as e:
                logger.error(f"Failed to download document {object_name} from MinIO: {e}")
                return

            chunks = self.chunk_pdf(str(temp_file_path))
            if not chunks:
                logger.warning(f"No text extracted from {object_name}")
                return
                
            self.upsert_chunks(chunks, source_metadata)


    def upsert_chunks(self, chunks: list[str], source_metadata: dict):
        if not chunks:
            return

        logger.info(f"Embedding and upserting {len(chunks)} chunks to Qdrant vector database")
        
        batch_size = 100
        all_vectors = []
        
        for i in range(0, len(chunks), batch_size):
            batch_chunks = chunks[i : i + batch_size]
            try:
                embed_response = self.gemini_client.models.embed_content(
                    model="gemini-embedding-2", 
                    contents=batch_chunks
                )
                embeddings = embed_response.embeddings or []
                batch_vectors = [embedding.values for embedding in embeddings]
                all_vectors.extend(batch_vectors)
            except Exception as e:
                logger.error(f"Failed to embed contents using Gemini API at batch starting index {i}: {e}")
                raise

        ids = []
        payloads = []
        
        safe_metadata = source_metadata or {}
        
        for chunk in chunks:
            ids.append(str(uuid.uuid4()))
            
            payload = {
                "text": chunk,
                **safe_metadata
            }
            payloads.append(payload)

        try:
            self.document_repository.upsert(ids=ids, vectors=all_vectors, payloads=payloads)
            logger.info(f"Successfully embedded and upserted {len(ids)} chunks.")
        except Exception as e:
            logger.error(f"Failed to upsert chunks to Qdrant: {e}")
            raise

    def chunk_pdf(self, file_path, chunk_size=1000, chunk_overlap=200) -> list[str] | None:
        logger.info(f"Splitting document '{file_path}' into chunks")
        if file_path.endswith('.pdf'):
            text = self._extract_text_from_pdf(file_path)
            return self._split_into_chunks(text, chunk_size, chunk_overlap)
        elif file_path.endswith('.docx'):
            text = self._extract_text_from_docx(file_path)
            return self._split_into_chunks(text, chunk_size, chunk_overlap)
        else:
            logger.error(f"Unsupported file format for path '{file_path}'")
            raise ValueError("Unsupported file format. Only PDF and DOCX are supported.")


    def _extract_text_from_pdf(self, file_path) -> str | None:
        if not os.path.exists(file_path):
            logger.error(f"The file {file_path} was not found.")
            raise FileNotFoundError(f"The file {file_path} was not found.")
        
        extracted_text = []

        try:
            with open(file_path, 'rb') as file:
                pdf_reader = PyPDF2.PdfReader(file)
                
                for page_num in range(len(pdf_reader.pages)):
                    page = pdf_reader.pages[page_num]
                    text = page.extract_text()
                    if text:
                        extracted_text.append(text)
                        
        except Exception as e:
            logger.error(f"An error occurred while reading the PDF: {e}")
            return None
        
        return "\n".join(extracted_text).strip()

    def _extract_text_from_docx(self, file_path) -> str | None:
        if not os.path.exists(file_path):
            logger.error(f"The file {file_path} was not found.")
            raise FileNotFoundError(f"The file {file_path} was not found.")
            
        extracted_text = []
        
        try:
            doc = docx.Document(file_path)
            
            for paragraph in doc.paragraphs:
                if paragraph.text:
                    extracted_text.append(paragraph.text)
                    
        except Exception as e:
            logger.error(f"An error occurred while reading the DOCX: {e}")
            return None
            
        return "\n".join(extracted_text).strip()



    def _split_into_chunks(self, text, chunk_size, chunk_overlap=200) -> list[str]:
        text_splitter = RecursiveCharacterTextSplitter(
            chunk_size=chunk_size,
            chunk_overlap=chunk_overlap,
            length_function=len,
            separators=["\n\n", "\n", " ", ""] 
        )
        
        return text_splitter.split_text(text)