from ctypes import cast
import datetime

import jwt
from sqlalchemy.orm import Session
from src.config import auth_config
from src.errors.errors import AuthError
from src.models.users import Users
from src.repositories.postgres.refresh_tokens_repository import RefreshTokensRepository
from src.repositories.postgres.users_repository import UsersRepository
from src.utils.auth_utils import AuthUtils

class TokensManager(AuthUtils):
    def __init__(self, db: Session):
        super().__init__()
        self.users_repository = UsersRepository(db)
        self.refresh_tokens_repository = RefreshTokensRepository(db)
        self.secret_key = auth_config.jwt_secret_key
        self.algorithm = auth_config.jwt_algorithm
        self.access_token_expire_minutes = auth_config.access_token_expire_minutes
        self.refresh_token_expire_days = auth_config.refresh_token_expire_days

    def _store_refresh_token(self, user: Users) -> str:
        expires_at = self._token_expiration(days=self.refresh_token_expire_days)
        refresh_token = self._encode_token(user, "refresh", expires_at)
        self.refresh_tokens_repository.create_token(refresh_token, user.id, expires_at)
        return refresh_token

    def issue_token_pair(self, user: Users):
        access_expires_at = self._token_expiration(minutes=self.access_token_expire_minutes)
        access_token = self._encode_token(user, "access", access_expires_at)
        refresh_token = self._store_refresh_token(user)
        return {
            "access_token": access_token,
            "refresh_token": refresh_token,
            "token_type": "bearer",
            "user": user,
        }

    def refresh_token(self, refresh_token: str):
        try:
            payload = jwt.decode(refresh_token, self.secret_key, algorithms=[self.algorithm])
        except jwt.ExpiredSignatureError:
            raise AuthError("Refresh token has expired", 401)
        except jwt.PyJWTError:
            raise AuthError("Invalid refresh token", 401)

        if payload.get("type") != "refresh":
            raise AuthError("Invalid refresh token", 401)

        token_row = self.refresh_tokens_repository.get_by_token(refresh_token)
        if not token_row:
             raise AuthError("Refresh token not found", 401)
                
        if token_row.expires_at < self._now():
            self.refresh_tokens_repository.delete(token_row)
            raise AuthError("Refresh token has expired", 401)

        user = self.users_repository.get_by_id(token_row.user_id)
        if not user:
            self.refresh_tokens_repository.delete(token_row)
            raise AuthError("User for refresh token not found", 401)

        self.refresh_tokens_repository.delete(token_row)
        return self.issue_token_pair(user)