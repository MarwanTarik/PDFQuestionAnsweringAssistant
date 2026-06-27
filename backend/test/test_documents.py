import dataclasses
from io import BytesIO
from uuid import UUID

import pytest
from fastapi.testclient import TestClient

from src.config import file_storage_config
from src.database import Base, SessionLocal, engine
from src.main import app
from src.models.conversations import Conversations
from src.models.documents import Documents
from src.models.users import Users


@pytest.fixture(autouse=True)
def reset_database():
    Base.metadata.drop_all(bind=engine)
    Base.metadata.create_all(bind=engine)
    yield


@pytest.fixture()
def client():
    return TestClient(app)


@pytest.fixture()
def db_session():
    session = SessionLocal()
    try:
        yield session
    finally:
        session.close()


def signup_payload(username: str = "marwan", email: str = "marwan@example.com", password: str = "secret123"):
    return {
        "username": username,
        "email": email,
        "password": password,
    }


def test_upload_document_enqueues_background_processing(client, db_session, monkeypatch, tmp_path):
    class MockStorageService:
        def __init__(self):
            self.bucket_name = "test-bucket"

        def upload_file(self, *, object_name: str, data, length: int, content_type: str):
            return object_name

        def download_file(self, *, object_name: str, local_path: str):
            pass

        def delete_file(self, *, object_name: str):
            pass

    monkeypatch.setattr("src.services.documents.documents_service.StorageService", MockStorageService)

    # Setup temporary isolated directory for this test
    test_upload_dir = tmp_path / "uploads"
    test_upload_dir.mkdir()
    
    # Clone the frozen config with the new temporary path
    test_config = dataclasses.replace(file_storage_config, upload_dir=str(test_upload_dir))
    
    # Inject the cloned config into the service namespace
    monkeypatch.setattr("src.services.documents.documents_service.file_storage_config", test_config)

    signup_response = client.post("/auth/signup", json=signup_payload())
    assert signup_response.status_code == 201

    access_token = signup_response.json()["access_token"]
    user_id = UUID(signup_response.json()["user"]["id"])

    conversation = Conversations(title="Upload test conversation", user_id=user_id)
    db_session.add(conversation)
    db_session.commit()
    db_session.refresh(conversation)

    processed_calls: list[tuple[str, dict[str, str]]] = []

    def fake_process_uploaded_document(file_path: str, source_metadata: dict[str, str]) -> None:
        processed_calls.append((file_path, source_metadata))

    monkeypatch.setattr("src.routes.documents._process_uploaded_document", fake_process_uploaded_document)

    response = client.post(
        "/documents/upload",
        headers={"Authorization": f"Bearer {access_token}"},
        files={"file": ("sample.pdf", BytesIO(b"%PDF-1.4\nFake PDF content"), "application/pdf")},
        data={
            "title": "Sample document",
            "uploaded_at_conversation_id": str(conversation.id),
        },
    )

    assert response.status_code == 201
    body = response.json()
    assert body["title"] == "Sample document"
    assert body["uploaded_at_conversation_id"] == str(conversation.id)
    assert body["user_id"] == str(user_id)
    assert body["file_path"]

    stored_document = db_session.query(Documents).one()
    assert stored_document.title == "Sample document"
    assert stored_document.uploaded_at_conversation_id == conversation.id
    assert stored_document.user_id == user_id

    assert len(processed_calls) == 1
    processed_file_path, processed_metadata = processed_calls[0]
    assert processed_file_path == stored_document.file_path
    assert processed_metadata == {
        "source": stored_document.file_path,
        "document_id": str(stored_document.id),
        "title": stored_document.title,
        "user_id": str(stored_document.user_id),
        "uploaded_at_conversation_id": str(stored_document.uploaded_at_conversation_id),
    }