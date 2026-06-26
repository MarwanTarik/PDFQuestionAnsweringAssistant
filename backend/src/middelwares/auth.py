from __future__ import annotations

from typing import Awaitable, Callable

import jwt
from fastapi import Request
from fastapi.responses import JSONResponse

from src.config import auth_config


PUBLIC_PATHS = {
	"/auth/login",
	"/auth/signup",
	"/auth/refresh",
	"/docs",
	"/redoc",
	"/openapi.json",
}


def _is_public_path(path: str) -> bool:
	return path in PUBLIC_PATHS or path.startswith("/docs/")


def _extract_bearer_token(authorization: str | None) -> str | None:
	if not authorization:
		return None
	parts = authorization.split()
	if len(parts) != 2 or parts[0].lower() != "bearer":
		return None
	return parts[1]


async def auth_middleware(request: Request, call_next: Callable[[Request], Awaitable]):
	if _is_public_path(request.url.path):
		return await call_next(request)

	token = _extract_bearer_token(request.headers.get("Authorization"))
	if not token:
		return JSONResponse(status_code=401, content={"detail": "Missing authorization token"})

	try:
		payload = jwt.decode(
			token,
			auth_config.jwt_secret_key,
			algorithms=[auth_config.jwt_algorithm],
		)
	except jwt.ExpiredSignatureError:
		return JSONResponse(status_code=401, content={"detail": "Access token has expired"})
	except jwt.PyJWTError:
		return JSONResponse(status_code=401, content={"detail": "Invalid access token"})

	if payload.get("type") != "access":
		return JSONResponse(status_code=401, content={"detail": "Invalid access token"})

	request.state.user = payload
	return await call_next(request)