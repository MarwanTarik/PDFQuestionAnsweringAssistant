from datetime import datetime
from typing import Optional

from src.models.refresh_tokens import RefreshToken
from src.repositories.postgres.base import BaseRepository


class RefreshTokensRepository(BaseRepository):
    def get_by_token(self, token: str) -> RefreshToken | None:
        return self.db.query(RefreshToken).filter_by(token=token).first()

    def create_token(self, token: str, user_id, expires_at: datetime):
        token_row = RefreshToken(
            token=token,
            user_id=user_id,
            expires_at=expires_at,
        )
        self.db.add(token_row)
        self.db.commit()
        self.db.refresh(token_row)
        return token_row

    def delete(self, token_row: RefreshToken):
        self.db.delete(token_row)
        self.db.commit()
