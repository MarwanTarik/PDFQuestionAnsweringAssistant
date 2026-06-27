from uuid import UUID

from src.models.users import Users
from src.repositories.postgres.base import BaseRepository


class UsersRepository(BaseRepository):
    def get_by_username(self, username: str):
        return self.db.query(Users).filter(Users.username == username).one_or_none()

    def get_by_email(self, email: str):
        return self.db.query(Users).filter(Users.email == email).one_or_none()

    def get_by_id(self, user_id: UUID):
        return self.db.query(Users).filter(Users.id == user_id).one_or_none()

    def create_user(self, username: str, email: str, hashed_password: str, salt: str):
        user = Users(
            username=username,
            email=email,
            hashed_password=hashed_password,
            salt=salt,
        )
        self.db.add(user)
        self.db.commit()
        self.db.refresh(user)
        return user
