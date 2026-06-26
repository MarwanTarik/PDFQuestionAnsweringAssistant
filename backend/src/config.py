from __future__ import annotations

import os
from dataclasses import dataclass

from dotenv import load_dotenv


load_dotenv()


def _required_env(*names: str) -> str:
    for name in names:
        value = os.getenv(name)
        if value:
            return value

    joined_names = " or ".join(names)
    raise RuntimeError(f"{joined_names} is not set")


def _optional_bool_env(name: str, default: bool = False) -> bool:
    value = os.getenv(name)
    if value is None:
        return default
    return value.lower() in {"1", "true", "yes", "on"}


@dataclass(frozen=True, slots=True)
class SQLAlchemyConfig:
    database_url: str


@dataclass(frozen=True, slots=True)
class AuthConfig:
    jwt_secret_key: str
    jwt_algorithm: str
    access_token_expire_minutes: int
    refresh_token_expire_days: int
    password_hash_iterations: int


@dataclass(frozen=True, slots=True)
class QdrantConfig:
    url: str | None
    api_key: str | None
    collection_name: str
    prefer_grpc: bool


sqlalchemy_config = SQLAlchemyConfig(
    database_url=_required_env("DATABASE_URL", "SQLALCHEMY_DATABASE_URL"),
)

auth_config = AuthConfig(
    jwt_secret_key=_required_env("JWT_SECRET_KEY"),
    jwt_algorithm=os.getenv("JWT_ALGORITHM", "HS256"),
    access_token_expire_minutes=int(_required_env("ACCESS_TOKEN_EXPIRE_MINUTES")),
    refresh_token_expire_days=int(_required_env("REFRESH_TOKEN_EXPIRE_DAYS")),
    password_hash_iterations=int(_required_env("PASSWORD_HASH_ITERATIONS")),
)

qdrant_config = QdrantConfig(
    url=os.getenv("QDRANT_URL"),
    api_key=os.getenv("QDRANT_API_KEY"),
    collection_name=os.getenv("QDRANT_COLLECTION_NAME", "documents"),
    prefer_grpc=_optional_bool_env("QDRANT_PREFER_GRPC"),
)