from uuid import UUID
from src.models.conversations import Conversations
from src.repositories.postgres.base import BaseRepository


class ConversationRepository(BaseRepository):
    def get_by_id(self, conversation_id: UUID):
        return self.db.query(Conversations).filter(Conversations.id == conversation_id).one_or_none()
    
    def get_by_user_id(self, user_id: UUID):
        return self.db.query(Conversations).filter(Conversations.user_id == user_id).order_by(Conversations.created_at.desc()).all()
    
    def create(self, conversation_data: dict):
        new_conversation = Conversations(**conversation_data)
        self.db.add(new_conversation)
        self.db.commit()
        self.db.refresh(new_conversation)
        return new_conversation

    def update(self, conversation_id: UUID, updated_data: dict):
        conversation = self.get_by_id(conversation_id)
        if conversation:
            for key, value in updated_data.items():
                setattr(conversation, key, value)
            self.db.commit()
            self.db.refresh(conversation)
        return conversation

    def delete(self, conversation_id: UUID):
        conversation = self.get_by_id(conversation_id)
        if conversation:
            self.db.delete(conversation)
            self.db.commit()
        return conversation