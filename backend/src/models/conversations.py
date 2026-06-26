import uuid

from sqlalchemy import TIMESTAMP, Column, String, Integer, text, UUID
from database import Base

class Conversations(Base):
    __tablename__ = "conversations"

    id = Column(UUID, primary_key=True)
    title = Column(String, nullable=False)
    user_id = Column(UUID, foreign_key="users.id", nullable=False)
    created_at = Column(TIMESTAMP(timezone=True), server_default=text('now()'))
    updated_at = Column(TIMESTAMP(timezone=True), server_default=text('now()'))