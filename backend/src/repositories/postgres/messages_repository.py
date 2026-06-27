from uuid import UUID
from src.models.messages import Messages
from src.repositories.postgres.base import BaseRepository


class MessagesRepository(BaseRepository):
    def get_by_id(self, message_id: UUID):
        return self.db.query(Messages).filter(Messages.id == message_id).one_or_none()

    def get_by_conversation_id(self, conversation_id: UUID):
        return (
            self.db.query(Messages)
            .filter(Messages.conversation_id == conversation_id)
            .order_by(Messages.created_at.asc())
            .all()
        )

    def create_message(self, message_data: dict):
        new_message = Messages(**message_data)
        self.db.add(new_message)
        self.db.commit()
        self.db.refresh(new_message)
        return new_message

    def delete(self, message_id: UUID):
        message = self.get_by_id(message_id)
        if message:
            self.db.delete(message)
            self.db.commit()
        return message
