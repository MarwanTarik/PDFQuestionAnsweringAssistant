import logging
import uuid
from pathlib import Path
from uuid import UUID

from fastapi import UploadFile
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from src.config import file_storage_config
from src.models.documents import Documents
from src.repositories.postgres.documents_repository import DocumentsRepository
from src.services.documents.storage_service import StorageService

logger = logging.getLogger(__name__)

class DocumentsService:
    def __init__(self, db: Session):
        self.db = db
        self.documents_repository = DocumentsRepository(db)
        self.storage_service = StorageService()
        
    def upload_document(
        self,
        *,
        title: str,
        uploaded_at_conversation_id: UUID,
        user_id: UUID,
        file: UploadFile,
    ) -> Documents:
        if not file.filename:
            logger.error("Upload failed: file name is missing")
            raise ValueError("File name is missing.")

        ext = Path(file.filename).suffix.lower()
        allowed_extensions = {".pdf", ".docx", ".doc"}
        if ext not in allowed_extensions:
            logger.warning(f"Upload failed: unsupported file extension '{ext}' for file '{file.filename}'")
            raise ValueError(f"Only {', '.join(allowed_extensions)} files are supported.")

        file_size = self._get_upload_size(file)
        if file_size > file_storage_config.max_file_size:
            logger.warning(f"Upload failed: file size {file_size} exceeds maximum limit of {file_storage_config.max_file_size} bytes")
            raise ValueError(
                f"File size exceeds the maximum allowed size of {file_storage_config.max_file_size} bytes."
            )

        doc_id = uuid.uuid4()
        unique_filename = f"{doc_id}{ext}"
        logger.info(f"Uploading file '{file.filename}' (size: {file_size} bytes) to storage as '{unique_filename}'")

        try:
            file.file.seek(0)
            self.storage_service.upload_file(
                object_name=unique_filename,
                data=file.file,
                length=file_size,
                content_type=file.content_type or "application/octet-stream",
            )
        except Exception as exc:
            logger.error(f"Failed to upload file to storage: {exc}")
            raise RuntimeError(f"Failed to upload file to storage: {exc}") from exc

        logger.info(f"Saving document metadata to DB: title='{title}', path='{unique_filename}'")
        try:
            document = self.documents_repository.create_document(
                {
                    "id": doc_id,
                    "title": title,
                    "file_path": unique_filename, 
                    "user_id": user_id,
                    "uploaded_at_conversation_id": uploaded_at_conversation_id,
                }
            )
            logger.info(f"Document '{title}' uploaded and registered successfully. Document ID: {document.id}")
            return document
        except IntegrityError as exc:
            logger.error(f"DB integrity error during document upload registration: {exc}")
            self.db.rollback()
            self._remove_from_storage(unique_filename)
            raise ValueError("Invalid user or conversation id.") from exc
        except Exception as exc:
            logger.error(f"Unexpected DB error during document upload registration: {exc}")
            self.db.rollback() 
            self._remove_from_storage(unique_filename)
            raise

    def _get_upload_size(self, file: UploadFile) -> int:
        file.file.seek(0, 2)
        file_size = file.file.tell()
        file.file.seek(0)
        return file_size

    def _remove_from_storage(self, object_name: str) -> None:
        logger.info(f"Removing file '{object_name}' from storage due to transaction rollback")
        try:
            self.storage_service.delete_file(object_name=object_name)
        except Exception as exc:
            logger.error(f"Failed to remove file '{object_name}' from storage: {exc}")