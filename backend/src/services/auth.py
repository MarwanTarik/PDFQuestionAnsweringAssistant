from sqlalchemy.orm import Session

from src.config import auth_config
from src.errors.errors import AuthError
from src.models.users import Users
from src.repositories.users_repository import UsersRepository
from src.services.tokens_manager import TokensManager
from src.utils.auth_utils import AuthUtils

class Auth(AuthUtils):
    def __init__(self, db: Session):
        super().__init__(auth_config.password_hash_iterations)
        self.users_repository = UsersRepository(db)
        self.tokens_manager = TokensManager(db)

    def authenticate_user(self, username: str, password: str):
        user = self.users_repository.get_by_username(username)
        if not user:
            return None
        if not self.verify_password(password, user.hashed_password, user.salt):
            return None
        return user

    def sign_up_user(self, username: str, email: str, password: str):
        if self.users_repository.get_by_username(username):
            raise AuthError("Username already exists", 409)
        if self.users_repository.get_by_email(email):
            raise AuthError("Email already exists", 409)

        salt, password_hash = self.hash_password(password)
        user = self.users_repository.create_user(
            username=username,
            email=email,
            hashed_password=password_hash,
            salt=salt,
        )
        return self.tokens_manager.issue_token_pair(user)

    def login_user(self, username: str, password: str):
        user = self.authenticate_user(username, password)
        if not user:
            raise AuthError("Invalid username or password", 401)
        return self.tokens_manager.issue_token_pair(user)

    def refresh_token(self, refresh_token: str):
        return self.tokens_manager.refresh_token(refresh_token)