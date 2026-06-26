from dataclasses import dataclass

@dataclass(slots=True)
class AuthError(Exception):
    detail: str
    status_code: int = 400