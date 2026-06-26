import uuid
from sqlalchemy import TIMESTAMP, Column, TIMESTAMP, text,String, UUID
from database import Base
    
class Documents(Base):
    __tablename__ = "documents"

    id = Column(UUID, primary_key=True, default=uuid.uuid4)
    title = Column(String, nullable=False)
    user_id = Column(UUID, foreign_key="users.id", nullable=False)
    uploaded_at_conversation_id = Column(UUID, foreign_key="conversations.id", nullable=False)
    created_at = Column(TIMESTAMP(timezone=True), server_default=text('now()'))
    updated_at = Column(TIMESTAMP(timezone=True), server_default=text('now()'))