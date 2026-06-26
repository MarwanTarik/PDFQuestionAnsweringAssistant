import hashlib
import hmac
import secrets
import uuid
from datetime import datetime, timedelta, timezone

import jwt

from src.config import auth_config
from src.models.users import Users

class AuthUtils:
    def __init__(self, password_iterations: int | None = None):
        self.password_iterations = password_iterations or auth_config.password_hash_iterations

    def hash_password(self, plain_password: str, salt: str | None = None) -> tuple[str, str]:
        salt_value = salt or secrets.token_hex(16)
        digest = hashlib.pbkdf2_hmac(
            "sha256",
            plain_password.encode("utf-8"),
            salt_value.encode("utf-8"),
            self.password_iterations,
        ).hex()
        return salt_value, digest

    def verify_password(self, plain_password: str, hashed_password: str, salt: str) -> bool:
        _, digest = self.hash_password(plain_password, salt)
        return hmac.compare_digest(digest, hashed_password)


    def _now(self) -> datetime:
        return datetime.now(timezone.utc)

    def _token_expiration(self, *, minutes: int = 0, days: int = 0) -> datetime:
        return self._now() + timedelta(minutes=minutes, days=days)

    def _encode_token(self, user: Users, token_type: str, expires_at: datetime) -> str:
        payload = {
            "sub": str(user.id),
            "username": user.username,
            "email": user.email,
            "type": token_type,
            "jti": str(uuid.uuid4()),
            "iat": self._now(),
            "exp": expires_at,
        }
        return jwt.encode(payload, self.secret_key, algorithm=self.algorithm)
