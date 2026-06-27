from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session

from src.errors.errors import AuthError
from src.services.auth.auth import Auth
from src.database import get_db
from src.schemas.auth import AuthResponse, LoginRequest, RefreshRequest, SignUpRequest


router = APIRouter(prefix="/auth", tags=["auth"])


def get_auth_service(db: Session = Depends(get_db)) -> Auth:
	return Auth(db)


@router.post("/signup", response_model=AuthResponse, status_code=status.HTTP_201_CREATED)
def sign_up(payload: SignUpRequest, auth_service: Auth = Depends(get_auth_service)):
	try:
		return auth_service.sign_up_user(
			username=payload.username,
			email=payload.email,
			password=payload.password,
		)
	except AuthError as exc:
		raise HTTPException(status_code=exc.status_code, detail=exc.detail) from exc


@router.post("/login", response_model=AuthResponse)
def login(payload: LoginRequest, auth_service: Auth = Depends(get_auth_service)):
	try:
		return auth_service.login_user(payload.username, payload.password)
	except AuthError as exc:
		raise HTTPException(status_code=exc.status_code, detail=exc.detail) from exc


@router.post("/refresh", response_model=AuthResponse)
def refresh(payload: RefreshRequest, auth_service: Auth = Depends(get_auth_service)):
	try:
		return auth_service.refresh_token(payload.refresh_token)
	except AuthError as exc:
		raise HTTPException(status_code=exc.status_code, detail=exc.detail) from exc
