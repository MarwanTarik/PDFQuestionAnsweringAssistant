from datetime import datetime
from uuid import UUID
from pydantic import BaseModel, ConfigDict


class MessageResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: UUID
    conversation_id: UUID
    content: str
    role: str
    created_at: datetime
    updated_at: datetime


class MessageCreateRequest(BaseModel):
    content: str


class ConversationResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: UUID
    title: str
    user_id: UUID
    created_at: datetime
    updated_at: datetime


class ConversationHistoryResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: UUID
    title: str
    user_id: UUID
    messages: list[MessageResponse]
    created_at: datetime
    updated_at: datetime


class ConversationCreateRequest(BaseModel):
    title: str


class AskRequest(BaseModel):
    content: str


class AskResponse(BaseModel):
    answer: str
    sources: list[str]
