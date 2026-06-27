
from datetime import datetime
from uuid import UUID

from pydantic import BaseModel, ConfigDict


class DocumentResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: UUID
    title: str
    file_path: str
    user_id: UUID
    uploaded_at_conversation_id: UUID
    created_at: datetime
    updated_at: datetime


class DocumentCreateRequest(BaseModel):
    title: str
    uploaded_at_conversation_id: UUID