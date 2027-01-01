import secrets
from fastapi import Header, HTTPException, status
from backend.app.core.config import get_settings


def require_management_key(x_ttle_management_key: str | None = Header(default=None)):
    expected = get_settings().management_api_key
    if not x_ttle_management_key or not secrets.compare_digest(x_ttle_management_key, expected):
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Valid management API key required")
