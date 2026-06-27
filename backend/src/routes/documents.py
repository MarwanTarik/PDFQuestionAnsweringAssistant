
from uuid import UUID

from fastapi import APIRouter, BackgroundTasks, Depends, File, Form, HTTPException, Request, UploadFile, status
from google import genai
from qdrant_client import QdrantClient
from sqlalchemy.orm import Session

from src.config import gemini_config, qdrant_config
from src.database import get_db
from src.schemas.document import DocumentResponse
from src.services.documents.documents_proccessor_service import DocumentsProcessorService
from src.services.documents.documents_service import DocumentsService


router = APIRouter(prefix="/documents", tags=["documents"])


def get_documents_service(db: Session = Depends(get_db)) -> DocumentsService:
    return DocumentsService(db)


def _build_qdrant_client() -> QdrantClient:
    if qdrant_config.url:
        return QdrantClient(
            url=qdrant_config.url,
            api_key=qdrant_config.api_key,
            prefer_grpc=qdrant_config.prefer_grpc,
        )

    return QdrantClient(api_key=qdrant_config.api_key, prefer_grpc=qdrant_config.prefer_grpc)


def _process_uploaded_document(object_name: str, source_metadata: dict[str, str]) -> None:
    processor = DocumentsProcessorService(
        qdrant_config.collection_name,
        genai.Client(api_key=gemini_config.api_key),
        _build_qdrant_client(),
    )
    processor.process_and_upsert(object_name, source_metadata)


@router.post("/upload", response_model=DocumentResponse, status_code=status.HTTP_201_CREATED)
def upload_document(
    request: Request,
    background_tasks: BackgroundTasks,
    title: str = Form(...),
    uploaded_at_conversation_id: UUID = Form(...),
    file: UploadFile = File(...),
    documents_service: DocumentsService = Depends(get_documents_service),
):
    user_payload = getattr(request.state, "user", None)
    user_sub = user_payload.get("sub") if user_payload else None
    if not user_sub:
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Unauthorized")

    try:
        user_id = UUID(user_sub)
    except ValueError as exc:
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Invalid user token") from exc

    try:
        document_res =  documents_service.upload_document(
            title=title,
            uploaded_at_conversation_id=uploaded_at_conversation_id,
            user_id=user_id,
            file=file,
        )

        background_tasks.add_task(
            _process_uploaded_document,
            str(document_res.file_path),
            {
                "source": str(document_res.file_path),
                "document_id": str(document_res.id),
                "title": str(document_res.title),
                "user_id": str(document_res.user_id),
                "uploaded_at_conversation_id": str(document_res.uploaded_at_conversation_id),
            },
        )

        return document_res
    except ValueError as exc:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=str(exc)) from exc