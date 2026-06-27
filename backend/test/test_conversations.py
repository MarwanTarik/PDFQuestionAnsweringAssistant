import pytest
from fastapi.testclient import TestClient
from uuid import UUID

from src.database import Base, SessionLocal, engine
from src.main import app
from src.models.conversations import Conversations
from src.models.messages import Messages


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


def signup_payload(username: str = "testuser", email: str = "test@example.com", password: str = "password123"):
    return {
        "username": username,
        "email": email,
        "password": password,
    }


def test_create_and_list_conversations(client, db_session):
    signup_response = client.post("/auth/signup", json=signup_payload())
    assert signup_response.status_code == 201
    access_token = signup_response.json()["access_token"]
    user_id = UUID(signup_response.json()["user"]["id"])

    response = client.post(
        "/conversations",
        headers={"Authorization": f"Bearer {access_token}"},
        json={"title": "Test Conversation"},
    )
    assert response.status_code == 201
    body = response.json()
    assert body["title"] == "Test Conversation"
    conversation_id = UUID(body["id"])
    assert body["user_id"] == str(user_id)

    # 3. List conversations
    list_response = client.get(
        "/conversations",
        headers={"Authorization": f"Bearer {access_token}"},
    )
    assert list_response.status_code == 200
    list_body = list_response.json()
    assert len(list_body) == 1
    assert list_body[0]["id"] == str(conversation_id)
    assert list_body[0]["title"] == "Test Conversation"


def test_get_conversation_history(client, db_session):
    # 1. Sign up user
    signup_response = client.post("/auth/signup", json=signup_payload())
    access_token = signup_response.json()["access_token"]
    user_id = UUID(signup_response.json()["user"]["id"])

    # 2. Create conversation directly in DB
    conversation = Conversations(title="History Conversation", user_id=user_id)
    db_session.add(conversation)
    db_session.commit()
    db_session.refresh(conversation)

    # 3. Add some messages directly in DB
    msg_user = Messages(conversation_id=conversation.id, content="Hello", role="user")
    msg_assistant = Messages(conversation_id=conversation.id, content="Hi there", role="assistant")
    db_session.add_all([msg_user, msg_assistant])
    db_session.commit()

    # 4. Fetch history
    history_response = client.get(
        f"/conversations/{conversation.id}",
        headers={"Authorization": f"Bearer {access_token}"},
    )
    assert history_response.status_code == 200
    body = history_response.json()
    assert body["id"] == str(conversation.id)
    assert body["title"] == "History Conversation"
    assert len(body["messages"]) == 2
    assert body["messages"][0]["content"] == "Hello"
    assert body["messages"][0]["role"] == "user"
    assert body["messages"][1]["content"] == "Hi there"
    assert body["messages"][1]["role"] == "assistant"


def test_ask_question_rag_flow(client, db_session, monkeypatch):
    # 1. Sign up user
    signup_response = client.post("/auth/signup", json=signup_payload())
    access_token = signup_response.json()["access_token"]
    user_id = UUID(signup_response.json()["user"]["id"])

    # 2. Create conversation
    conversation = Conversations(title="Ask Conversation", user_id=user_id)
    db_session.add(conversation)
    db_session.commit()
    db_session.refresh(conversation)

    # Mock ConversationsService methods to avoid calls to actual Qdrant / Gemini
    mock_answer = "Mocked response based on context"
    mock_sources = ["document_1.pdf"]

    def mock_ask_question(self, conversation_id, user_id, content):
        # Emulate saving user message and assistant reply to DB
        self.messages_repository.create_message({
            "conversation_id": conversation_id,
            "content": content,
            "role": "user"
        })
        self.messages_repository.create_message({
            "conversation_id": conversation_id,
            "content": mock_answer,
            "role": "assistant"
        })
        return mock_answer, mock_sources

    monkeypatch.setattr("src.services.documents.conversations_service.ConversationsService.ask_question", mock_ask_question)

    # 3. Post user query
    ask_response = client.post(
        f"/conversations/{conversation.id}/ask",
        headers={"Authorization": f"Bearer {access_token}"},
        json={"content": "What is clause 4?"},
    )
    assert ask_response.status_code == 200
    body = ask_response.json()
    assert body["answer"] == mock_answer
    assert body["sources"] == mock_sources

    # 4. Check if messages were indeed persisted in DB
    messages = db_session.query(Messages).filter(Messages.conversation_id == conversation.id).all()
    assert len(messages) == 2
    assert messages[0].content == "What is clause 4?"
    assert messages[0].role == "user"
    assert messages[1].content == mock_answer
    assert messages[1].role == "assistant"


def test_search_documents_flow(client, db_session, monkeypatch):
    # 1. Sign up user
    signup_response = client.post("/auth/signup", json=signup_payload())
    access_token = signup_response.json()["access_token"]

    mock_search_results = {
        "contexts": ["Clause 4 states that the contract is terminated on notice.", "Some other context"],
        "sources": ["agreement.pdf"]
    }

    def mock_search_documents(self, user_id, query, top_k=5):
        return mock_search_results

    monkeypatch.setattr("src.services.documents.conversations_service.ConversationsService.search_documents", mock_search_documents)

    # 2. Run search endpoint
    search_response = client.get(
        "/conversations/search/documents",
        headers={"Authorization": f"Bearer {access_token}"},
        params={"q": "contract termination", "limit": 2},
    )
    assert search_response.status_code == 200
    body = search_response.json()
    assert body["contexts"] == mock_search_results["contexts"]
    assert body["sources"] == mock_search_results["sources"]
