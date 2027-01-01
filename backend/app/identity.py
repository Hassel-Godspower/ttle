import hashlib
from datetime import datetime, timedelta, timezone
import jwt
from argon2 import PasswordHasher
from argon2.exceptions import VerifyMismatchError, VerificationError
from fastapi import HTTPException
from sqlalchemy import select
from sqlalchemy.orm import Session
from backend.app.core.config import get_settings
from backend.app.models import UserAccount, RoleAssignment, Role, AccountSession, Tenant

_passwords = PasswordHasher(time_cost=3, memory_cost=65536, parallelism=2)

def hash_password(password: str) -> str:
    return _passwords.hash(password)

def verify_password(password: str, encoded: str) -> bool:
    try:
        return _passwords.verify(encoded, password)
    except (VerifyMismatchError, VerificationError):
        return False

def token_hash(token: str) -> str:
    return hashlib.sha256(token.encode("utf-8")).hexdigest()

def issue_access_token(account: UserAccount, role_codes: list[str], session_id: str) -> str:
    now = datetime.now(timezone.utc)
    return jwt.encode({"sub": account.id, "tid": account.tenant_id, "roles": role_codes, "jti": session_id, "iat": now, "exp": now + timedelta(minutes=15), "iss": "ttle"}, get_settings().jwt_secret, algorithm="HS256")

def decode_access_token(authorization: str | None, db: Session) -> UserAccount:
    if not authorization or not authorization.startswith("Bearer "):
        raise HTTPException(401, "Bearer access token required")
    try:
        claims = jwt.decode(authorization[7:], get_settings().jwt_secret, algorithms=["HS256"], issuer="ttle")
    except jwt.PyJWTError:
        raise HTTPException(401, "Invalid or expired access token")
    account = db.get(UserAccount, claims.get("sub"))
    session = db.get(AccountSession, claims.get("jti"))
    now = datetime.now(timezone.utc)
    if not account or account.tenant_id != claims.get("tid") or account.status != "active":
        raise HTTPException(401, "Account is inactive or unavailable")
    tenant = db.get(Tenant, account.tenant_id)
    if not tenant or not tenant.active:
        raise HTTPException(401, "Customer tenant is inactive or unavailable")
    if not session or session.account_id != account.id or session.revoked_at or session.expires_at.replace(tzinfo=timezone.utc) <= now:
        raise HTTPException(401, "Session is revoked or expired")
    return account

def account_roles(db: Session, account_id: str) -> list[str]:
    return list(db.scalars(select(Role.code).join(RoleAssignment, RoleAssignment.role_id == Role.id).where(RoleAssignment.account_id == account_id)))
