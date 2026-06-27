import logging
from sqlalchemy.orm import Session
from typing import cast

from src.config import auth_config
from src.errors.errors import AuthError
from src.models.users import Users
from src.repositories.postgres.users_repository import UsersRepository
from src.services.auth.tokens_manager import TokensManager
from src.utils.auth_utils import AuthUtils

logger = logging.getLogger(__name__)

class Auth(AuthUtils):
    def __init__(self, db: Session):
        super().__init__(auth_config.password_hash_iterations)
        self.users_repository = UsersRepository(db)
        self.tokens_manager = TokensManager(db)

    def authenticate_user(self, username: str, password: str):
        user = self.users_repository.get_by_username(username)
        if not user:
            logger.warning(f"Failed authentication: user '{username}' not found")
            return None
        if not self.verify_password(password, cast(str, user.hashed_password), cast(str, user.salt)):
            logger.warning(f"Failed authentication: incorrect password for user '{username}'")
            return None
        return user

    def sign_up_user(self, username: str, email: str, password: str):
        logger.info(f"Attempting to sign up user '{username}' with email '{email}'")
        if self.users_repository.get_by_username(username):
            logger.warning(f"Signup failed: username '{username}' already exists")
            raise AuthError("Username already exists", 409)
        if self.users_repository.get_by_email(email):
            logger.warning(f"Signup failed: email '{email}' already exists")
            raise AuthError("Email already exists", 409)

        salt, password_hash = self.hash_password(password)
        user = self.users_repository.create_user(
            username=username,
            email=email,
            hashed_password=password_hash,
            salt=salt,
        )
        logger.info(f"User '{username}' signed up successfully with ID {user.id}")
        return self.tokens_manager.issue_token_pair(user)

    def login_user(self, username: str, password: str):
        logger.info(f"Attempting to login user '{username}'")
        user = self.authenticate_user(username, password)
        if not user:
            raise AuthError("Invalid username or password", 401)
        logger.info(f"User '{username}' logged in successfully")
        return self.tokens_manager.issue_token_pair(user)

    def refresh_token(self, refresh_token: str):
        logger.info("Attempting to refresh token pair")
        return self.tokens_manager.refresh_token(refresh_token)