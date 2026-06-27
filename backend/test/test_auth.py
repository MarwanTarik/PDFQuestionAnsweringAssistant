import os
from uuid import UUID
import pytest
from fastapi import FastAPI, Request
from fastapi.testclient import TestClient
from src.database import Base, SessionLocal, engine
from src.main import app
from src.middelwares.auth import auth_middleware 
from src.models.refresh_tokens import RefreshToken 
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


def test_signup_creates_user_and_tokens(client, db_session):
    response = client.post("/auth/signup", json=signup_payload())

    assert response.status_code == 201
    body = response.json()
    assert body["token_type"] == "bearer"
    assert body["access_token"]
    assert body["refresh_token"]
    assert body["user"]["username"] == "marwan"
    assert body["user"]["email"] == "marwan@example.com"
    assert isinstance(body["user"]["id"], str)
    assert UUID(body["user"]["id"]) 

    users = db_session.query(Users).all()
    refresh_tokens = db_session.query(RefreshToken).all()
    assert len(users) == 1
    assert len(refresh_tokens) == 1


def test_login_returns_new_token_pair(client, db_session):
    signup_response = client.post("/auth/signup", json=signup_payload())
    assert signup_response.status_code == 201

    login_response = client.post(
        "/auth/login",
        json={"email": "marwan@example.com", "password": "secret123"},
    )

    assert login_response.status_code == 200
    body = login_response.json()
    assert body["access_token"]
    assert body["refresh_token"]
    assert body["token_type"] == "bearer"
    assert body["user"]["username"] == "marwan"
    assert body["user"]["email"] == "marwan@example.com"
    assert isinstance(body["user"]["id"], str)

    assert db_session.query(RefreshToken).count() == 2


def test_refresh_rotates_refresh_token(client, db_session):
    signup_response = client.post("/auth/signup", json=signup_payload())
    refresh_token = signup_response.json()["refresh_token"]

    response = client.post("/auth/refresh", json={"refresh_token": refresh_token})

    assert response.status_code == 200
    body = response.json()
    assert body["access_token"]
    assert body["refresh_token"]
    assert body["token_type"] == "bearer"
    assert body["refresh_token"] != refresh_token
    assert body["user"]["username"] == "marwan"
    assert isinstance(body["user"]["id"], str)
    assert db_session.query(RefreshToken).count() == 1


def test_login_rejects_invalid_password(client):
    client.post("/auth/signup", json=signup_payload())

    response = client.post(
        "/auth/login",
        json={"email": "marwan@example.com", "password": "wrong-password"},
    )

    assert response.status_code == 401


def test_refresh_rejects_unknown_token(client):
    response = client.post("/auth/refresh", json={"refresh_token": "invalid-token"})

    assert response.status_code == 401


def test_auth_middleware_allows_access_tokens_and_blocks_missing_tokens(client):
    signup_response = client.post("/auth/signup", json=signup_payload())
    access_token = signup_response.json()["access_token"]

    protected_app = FastAPI()
    protected_app.middleware("http")(auth_middleware)

    @protected_app.get("/protected")
    def protected(request: Request):
        return {"username": request.state.user["username"]}

    protected_client = TestClient(protected_app)

    denied_response = protected_client.get("/protected")
    assert denied_response.status_code == 401
    assert "detail" in denied_response.json()

    allowed_response = protected_client.get(
        "/protected",
        headers={"Authorization": f"Bearer {access_token}"},
    )

    assert allowed_response.status_code == 200
    assert allowed_response.json()["username"] == "marwan"