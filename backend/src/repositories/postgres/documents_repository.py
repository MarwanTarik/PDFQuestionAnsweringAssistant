from uuid import UUID

from src.models.documents import Documents
from src.repositories.postgres.base import BaseRepository


class DocumentsRepository(BaseRepository):
    def get_by_id(self, document_id: UUID):
        return self.db.query(Documents).filter(Documents.id == document_id).one_or_none()
    
    def create(self, document_data: dict):
        new_document = Documents(**document_data)
        self.db.add(new_document)
        self.db.commit()
        self.db.refresh(new_document)
        return new_document

    def create_document(self, document_data: dict):
        return self.create(document_data)
    
    def update(self, document_id: UUID, updated_data: dict):
        document = self.get_by_id(document_id)
        if document:
            for key, value in updated_data.items():
                setattr(document, key, value)
            self.db.commit()
            self.db.refresh(document)
        return document

    def update_document_file_path(self, document_id: UUID, file_path: str):
        return self.update(document_id, {"file_path": file_path})
    
    def delete(self, document_id: UUID):
        document = self.get_by_id(document_id)
        if document:
            self.db.delete(document)
            self.db.commit()
        return document
    