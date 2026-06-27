from uuid import UUID
from fastapi import APIRouter, Depends, HTTPException, Request, status
from fastapi.responses import StreamingResponse
from google import genai
from qdrant_client import QdrantClient
from sqlalchemy.orm import Session

from src.config import gemini_config, qdrant_config
from src.database import get_db
from src.schemas.conversation import (
    AskRequest,
    AskResponse,
    ConversationCreateRequest,
    ConversationHistoryResponse,
    ConversationResponse,
)
from src.services.documents.conversations_service import ConversationsService


router = APIRouter(prefix="/conversations", tags=["conversations"])


def _build_qdrant_client() -> QdrantClient:
    if qdrant_config.url:
        return QdrantClient(
            url=qdrant_config.url,
            api_key=qdrant_config.api_key,
            prefer_grpc=qdrant_config.prefer_grpc,
        )
    return QdrantClient(api_key=qdrant_config.api_key, prefer_grpc=qdrant_config.prefer_grpc)


def get_conversations_service(db: Session = Depends(get_db)) -> ConversationsService:
    qdrant_client = _build_qdrant_client()
    gemini_client = genai.Client(api_key=gemini_config.api_key)
    return ConversationsService(db, qdrant_client, gemini_client)


def _get_user_id(request: Request) -> UUID:
    user_payload = getattr(request.state, "user", None)
    user_sub = user_payload.get("sub") if user_payload else None
    if not user_sub:
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Unauthorized")
    try:
        return UUID(user_sub)
    except ValueError as exc:
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Invalid user token") from exc


@router.post("", response_model=ConversationResponse, status_code=status.HTTP_201_CREATED)
def create_conversation(
    request: Request,
    payload: ConversationCreateRequest,
    conversations_service: ConversationsService = Depends(get_conversations_service),
):
    user_id = _get_user_id(request)
    return conversations_service.create_conversation(payload.title, user_id)


@router.get("", response_model=list[ConversationResponse])
def get_conversations(
    request: Request,
    conversations_service: ConversationsService = Depends(get_conversations_service),
):
    user_id = _get_user_id(request)
    return conversations_service.get_conversations(user_id)


@router.get("/{conversation_id}", response_model=ConversationHistoryResponse)
def get_conversation_history(
    request: Request,
    conversation_id: UUID,
    conversations_service: ConversationsService = Depends(get_conversations_service),
):
    user_id = _get_user_id(request)
    try:
        return conversations_service.get_conversation_history(conversation_id, user_id)
    except ValueError as exc:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=str(exc)) from exc


@router.post("/{conversation_id}/ask", response_model=AskResponse)
def ask_question(
    request: Request,
    conversation_id: UUID,
    payload: AskRequest,
    conversations_service: ConversationsService = Depends(get_conversations_service),
):
    user_id = _get_user_id(request)
    try:
        answer, sources = conversations_service.ask_question(conversation_id, user_id, payload.content)
        return AskResponse(answer=answer, sources=sources)
    except ValueError as exc:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=str(exc)) from exc
    except Exception as exc:
        raise HTTPException(status_code=status.HTTP_500_INTERNAL_SERVER_ERROR, detail=str(exc)) from exc


@router.post("/{conversation_id}/ask/stream")
def ask_question_stream(
    request: Request,
    conversation_id: UUID,
    payload: AskRequest,
    conversations_service: ConversationsService = Depends(get_conversations_service),
):
    user_id = _get_user_id(request)
    try:
        generator = conversations_service.ask_question_stream(conversation_id, user_id, payload.content)
        return StreamingResponse(generator, media_type="text/event-stream")
    except ValueError as exc:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=str(exc)) from exc
    except Exception as exc:
        raise HTTPException(status_code=status.HTTP_500_INTERNAL_SERVER_ERROR, detail=str(exc)) from exc


@router.get("/search/documents")
def search_documents(
    request: Request,
    q: str,
    limit: int = 5,
    conversations_service: ConversationsService = Depends(get_conversations_service),
):
    user_id = _get_user_id(request)
    if not q:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="Query parameter 'q' is required")
    try:
        return conversations_service.search_documents(user_id, q, limit)
    except Exception as exc:
        raise HTTPException(status_code=status.HTTP_500_INTERNAL_SERVER_ERROR, detail=str(exc)) from exc


@router.patch("/{conversation_id}", response_model=ConversationResponse)
def update_conversation(
    request: Request,
    conversation_id: UUID,
    payload: ConversationCreateRequest,
    conversations_service: ConversationsService = Depends(get_conversations_service),
):
    user_id = _get_user_id(request)
    try:
        return conversations_service.update_conversation(conversation_id, user_id, payload.title)
    except ValueError as exc:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=str(exc)) from exc
    except Exception as exc:
        raise HTTPException(status_code=status.HTTP_500_INTERNAL_SERVER_ERROR, detail=str(exc)) from exc
