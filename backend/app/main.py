from datetime import datetime, timezone, timedelta
from uuid import uuid4
import secrets
from fastapi import Depends, FastAPI, HTTPException, Header
from sqlalchemy import select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session
from backend.app.core.config import get_settings
from backend.app.db import get_db
from backend.app.models import Tenant, QRIdentity, OperationalEvent, TenantSettings, OrgUnit, Employee, UserAccount, Role, RoleAssignment, ActivationInvite, AccountSession
from backend.app.schemas import TenantCreate, TenantRead, QRCreate, QRRead, EventCreate, EventRead
from backend.app.org_schemas import TenantSettingsIn, OrgUnitIn, EmployeeIn, RoleIn, RoleGrantIn, ActivateIn, LoginIn
from backend.app.security import require_management_key
from backend.app.identity import hash_password, verify_password, token_hash, issue_access_token, account_roles, decode_access_token

settings = get_settings()
app = FastAPI(title=settings.service_name, version="0.3.0", description="TTLE organizational identity foundation. Bootstrap management-key endpoints are transitional; production OIDC and operational authorization remain required.")


@app.get("/health")
def health():
    return {"status": "ok", "service": "ttle-foundation", "version": "0.3.0"}


@app.post("/api/v1/tenants", response_model=TenantRead, status_code=201, dependencies=[Depends(require_management_key)])
def create_tenant(body: TenantCreate, db: Session = Depends(get_db)):
    tenant = Tenant(id=str(uuid4()), name=body.name, slug=body.slug)
    db.add(tenant)
    try:
        db.commit()
    except IntegrityError:
        db.rollback()
        raise HTTPException(409, "Tenant slug already exists")
    db.refresh(tenant)
    return tenant


@app.put("/api/v1/tenants/{tenant_id}/settings", dependencies=[Depends(require_management_key)])
def upsert_tenant_settings(tenant_id: str, body: TenantSettingsIn, db: Session = Depends(get_db)):
    if not db.get(Tenant, tenant_id):
        raise HTTPException(404, "Tenant not found")
    row = db.get(TenantSettings, tenant_id)
    if not row:
        row = TenantSettings(tenant_id=tenant_id, **body.model_dump())
        db.add(row)
    else:
        for key, value in body.model_dump().items():
            setattr(row, key, value)
    try:
        db.commit()
    except IntegrityError:
        db.rollback()
        raise HTTPException(409, "Employee portal slug already in use")
    return {"tenant_id": tenant_id, **body.model_dump(), "portal_url": f"{settings.portal_base_url}/portal/{body.employee_portal_slug}"}


@app.post("/api/v1/tenants/{tenant_id}/org-units", status_code=201, dependencies=[Depends(require_management_key)])
def create_org_unit(tenant_id: str, body: OrgUnitIn, db: Session = Depends(get_db)):
    if not db.get(Tenant, tenant_id):
        raise HTTPException(404, "Tenant not found")
    if body.parent_id:
        parent = db.get(OrgUnit, body.parent_id)
        if not parent or parent.tenant_id != tenant_id or not parent.active:
            raise HTTPException(400, "Parent unit must be active and belong to this tenant")
    row = OrgUnit(id=str(uuid4()), tenant_id=tenant_id, **body.model_dump())
    db.add(row)
    try:
        db.commit()
    except IntegrityError:
        db.rollback()
        raise HTTPException(409, "Org-unit code already exists in this tenant")
    return {"id": row.id, "tenant_id": tenant_id, **body.model_dump(), "active": row.active}


@app.post("/api/v1/tenants/{tenant_id}/employees", status_code=201, dependencies=[Depends(require_management_key)])
def create_employee(tenant_id: str, body: EmployeeIn, db: Session = Depends(get_db)):
    if not db.get(Tenant, tenant_id):
        raise HTTPException(404, "Tenant not found")
    if body.org_unit_id:
        unit = db.get(OrgUnit, body.org_unit_id)
        if not unit or unit.tenant_id != tenant_id:
            raise HTTPException(400, "Org unit must belong to this tenant")
    if body.manager_id:
        manager = db.get(Employee, body.manager_id)
        if not manager or manager.tenant_id != tenant_id or not manager.active:
            raise HTTPException(400, "Manager must be active and belong to this tenant")
    row = Employee(id=str(uuid4()), tenant_id=tenant_id, **body.model_dump())
    db.add(row)
    try:
        db.commit()
    except IntegrityError:
        db.rollback()
        raise HTTPException(409, "Employee number already exists")
    return {"id": row.id, "tenant_id": tenant_id, **body.model_dump(), "active": row.active}


@app.post("/api/v1/tenants/{tenant_id}/roles", status_code=201, dependencies=[Depends(require_management_key)])
def create_role(tenant_id: str, body: RoleIn, db: Session = Depends(get_db)):
    if not db.get(Tenant, tenant_id):
        raise HTTPException(404, "Tenant not found")
    row = Role(id=str(uuid4()), tenant_id=tenant_id, **body.model_dump())
    db.add(row)
    try:
        db.commit()
    except IntegrityError:
        db.rollback()
        raise HTTPException(409, "Role code already exists in this tenant")
    return {"id": row.id, "tenant_id": tenant_id, **body.model_dump()}


@app.post("/api/v1/tenants/{tenant_id}/accounts/{account_id}/roles", status_code=201, dependencies=[Depends(require_management_key)])
def grant_role(tenant_id: str, account_id: str, body: RoleGrantIn, db: Session = Depends(get_db)):
    account, role = db.get(UserAccount, account_id), db.get(Role, body.role_id)
    if not account or account.tenant_id != tenant_id or not role or role.tenant_id != tenant_id:
        raise HTTPException(404, "Account or role not found in tenant")
    if body.scope_type == "tenant" and body.scope_id is not None:
        raise HTTPException(400, "Tenant-scoped roles must not specify scope_id")
    if body.scope_type != "tenant":
        unit = db.get(OrgUnit, body.scope_id) if body.scope_id else None
        if not unit or unit.tenant_id != tenant_id or unit.unit_type != body.scope_type:
            raise HTTPException(400, "Scope must identify a matching org unit in this tenant")
    row = RoleAssignment(id=str(uuid4()), tenant_id=tenant_id, account_id=account_id, role_id=role.id, scope_type=body.scope_type, scope_id=body.scope_id)
    db.add(row)
    try:
        db.commit()
    except IntegrityError:
        db.rollback()
        raise HTTPException(409, "Role assignment already exists")
    return {"id": row.id, "account_id": account_id, "role_id": role.id, "scope_type": row.scope_type, "scope_id": row.scope_id}


@app.post("/api/v1/tenants/{tenant_id}/employees/{employee_id}/invite", status_code=201, dependencies=[Depends(require_management_key)])
def invite_employee(tenant_id: str, employee_id: str, db: Session = Depends(get_db)):
    employee = db.get(Employee, employee_id)
    if not employee or employee.tenant_id != tenant_id or not employee.active:
        raise HTTPException(404, "Active employee not found in tenant")
    account = db.scalar(select(UserAccount).where(UserAccount.tenant_id == tenant_id, UserAccount.employee_id == employee_id))
    if account and account.status == "active":
        raise HTTPException(409, "Employee already has an active account")
    if not account:
        account = UserAccount(id=str(uuid4()), tenant_id=tenant_id, employee_id=employee_id, email=employee.email.lower(), status="invited")
        db.add(account)
        db.flush()
    raw = secrets.token_urlsafe(48)
    invite = ActivationInvite(id=str(uuid4()), tenant_id=tenant_id, account_id=account.id, token_hash=token_hash(raw), expires_at=datetime.now(timezone.utc) + timedelta(hours=24))
    db.add(invite)
    db.commit()
    portal = db.get(TenantSettings, tenant_id)
    slug = portal.employee_portal_slug if portal else tenant_id
    return {"account_id": account.id, "activation_url": f"{settings.portal_base_url}/portal/{slug}/activate?token={raw}", "expires_in_hours": 24, "delivery": "URL returned to authorized management caller; connect an approved email delivery provider before production."}


@app.post("/api/v1/accounts/activate")
def activate_account(body: ActivateIn, db: Session = Depends(get_db)):
    invite = db.scalar(select(ActivationInvite).where(ActivationInvite.token_hash == token_hash(body.token)))
    now = datetime.now(timezone.utc)
    if not invite or invite.used_at or invite.expires_at.replace(tzinfo=timezone.utc) < now:
        raise HTTPException(400, "Activation link is invalid, expired, or already used")
    account = db.get(UserAccount, invite.account_id)
    employee = db.get(Employee, account.employee_id) if account else None
    if not account or not employee or not employee.active or account.tenant_id != invite.tenant_id:
        raise HTTPException(400, "Account cannot be activated")
    account.password_hash = hash_password(body.password)
    account.status = "active"
    invite.used_at = now
    db.commit()
    return {"status": "active", "account_id": account.id}


@app.post("/api/v1/auth/login")
def login(body: LoginIn, db: Session = Depends(get_db)):
    tenant = db.scalar(select(Tenant).where(Tenant.slug == body.tenant_slug, Tenant.active.is_(True)))
    if not tenant:
        raise HTTPException(401, "Invalid tenant or credentials")
    account = db.scalar(select(UserAccount).where(UserAccount.tenant_id == tenant.id, UserAccount.email == str(body.email).lower()))
    now = datetime.now(timezone.utc)
    locked = account and account.locked_until and account.locked_until.replace(tzinfo=timezone.utc) > now
    if not account or account.status != "active" or locked or not account.password_hash or not verify_password(body.password, account.password_hash):
        if account:
            account.failed_login_count += 1
            if account.failed_login_count >= 8:
                account.locked_until = now + timedelta(minutes=15)
            db.commit()
        raise HTTPException(401, "Invalid tenant or credentials")
    account.failed_login_count, account.locked_until, account.last_login_at = 0, None, now
    roles = account_roles(db, account.id)
    session_id = str(uuid4())
    db.add(AccountSession(id=session_id, tenant_id=tenant.id, account_id=account.id, expires_at=now + timedelta(minutes=15)))
    db.commit()
    return {"access_token": issue_access_token(account, roles, session_id), "token_type": "bearer", "expires_in": 900, "account_id": account.id, "tenant_id": tenant.id, "roles": roles}


@app.get("/api/v1/me")
def me(authorization: str | None = Header(default=None), db: Session = Depends(get_db)):
    account = decode_access_token(authorization, db)
    employee = db.get(Employee, account.employee_id)
    return {"id": account.id, "tenant_id": account.tenant_id, "employee_id": account.employee_id, "email": account.email, "status": account.status, "full_name": employee.full_name if employee else None, "roles": account_roles(db, account.id)}


@app.post("/api/v1/tenants/{tenant_id}/qr-identities", response_model=QRRead, status_code=201, dependencies=[Depends(require_management_key)])
def issue_qr(tenant_id: str, body: QRCreate, db: Session = Depends(get_db)):
    tenant = db.get(Tenant, tenant_id)
    if not tenant or not tenant.active:
        raise HTTPException(404, "Active tenant not found")
    public_id = secrets.token_urlsafe(32)
    record = QRIdentity(id=str(uuid4()), tenant_id=tenant_id, public_id=public_id, subject_type=body.subject_type, subject_id=body.subject_id, issued_by=body.issued_by)
    db.add(record)
    db.commit()
    return QRRead(id=record.id, tenant_id=tenant_id, public_id=public_id, subject_type=body.subject_type, subject_id=body.subject_id, status=record.status, resolver_url=f"{settings.public_base_url}/q/{public_id}")


@app.get("/q/{public_id}")
def resolve_qr(public_id: str, db: Session = Depends(get_db)):
    record = db.scalar(select(QRIdentity).where(QRIdentity.public_id == public_id, QRIdentity.status == "active"))
    if not record:
        raise HTTPException(404, "QR identity is unknown, inactive, or revoked")
    return {"status": "active", "message": "QR identity recognized. Authenticate and authorize before accessing protected subject information."}


@app.post("/api/v1/tenants/{tenant_id}/events", response_model=EventRead, status_code=201, dependencies=[Depends(require_management_key)])
def ingest_event(tenant_id: str, body: EventCreate, db: Session = Depends(get_db)):
    tenant = db.get(Tenant, tenant_id)
    if not tenant or not tenant.active:
        raise HTTPException(404, "Active tenant not found")
    existing = db.scalar(select(OperationalEvent).where(OperationalEvent.tenant_id == tenant_id, OperationalEvent.idempotency_key == body.idempotency_key))
    if existing:
        return existing
    event = OperationalEvent(id=str(uuid4()), tenant_id=tenant_id, event_type=body.event_type, subject_type=body.subject_type, subject_id=body.subject_id, actor_id=body.actor_id, event_time=body.event_time, idempotency_key=body.idempotency_key, correlation_id=body.correlation_id, payload=body.payload, source=body.source, provenance="submitted through TTLE foundation API")
    db.add(event)
    try:
        db.commit()
    except IntegrityError:
        db.rollback()
        existing = db.scalar(select(OperationalEvent).where(OperationalEvent.tenant_id == tenant_id, OperationalEvent.idempotency_key == body.idempotency_key))
        if existing:
            return existing
        raise HTTPException(409, "Event conflict")
    db.refresh(event)
    return event


@app.get("/api/v1/tenants/{tenant_id}/events", response_model=list[EventRead], dependencies=[Depends(require_management_key)])
def list_events(tenant_id: str, db: Session = Depends(get_db)):
    if not db.get(Tenant, tenant_id):
        raise HTTPException(404, "Tenant not found")
    return list(db.scalars(select(OperationalEvent).where(OperationalEvent.tenant_id == tenant_id).order_by(OperationalEvent.recorded_at)))


def current_account(authorization: str | None = Header(default=None), db: Session = Depends(get_db)):
    return decode_access_token(authorization, db)


def _has_scoped_role(db: Session, account: UserAccount, role_codes: set[str], allowed_scope_id: str | None = None) -> bool:
    rows = db.execute(select(Role.code, RoleAssignment.scope_type, RoleAssignment.scope_id)
        .join(RoleAssignment, RoleAssignment.role_id == Role.id)
        .where(RoleAssignment.account_id == account.id, Role.tenant_id == account.tenant_id)).all()
    for code, scope_type, scope_id in rows:
        if code not in role_codes:
            continue
        if scope_type == "tenant":
            return True
        if allowed_scope_id and scope_type in {"department", "team", "facility"} and scope_id == allowed_scope_id:
            return True
    return False


@app.get("/api/v1/portal/{portal_slug}/branding")
def portal_branding(portal_slug: str, db: Session = Depends(get_db)):
    row = db.scalar(select(TenantSettings).where(TenantSettings.employee_portal_slug == portal_slug))
    if not row:
        raise HTTPException(404, "Employee portal not found")
    tenant = db.get(Tenant, row.tenant_id)
    if not tenant or not tenant.active:
        raise HTTPException(404, "Employee portal unavailable")
    return {"company_name": row.legal_name or tenant.name, "logo_url": row.logo_url,
            "primary_color": row.primary_color, "secondary_color": row.secondary_color,
            "timezone": row.timezone, "portal_slug": row.employee_portal_slug}


@app.get("/api/v1/portal/me")
def portal_home(account: UserAccount = Depends(current_account), db: Session = Depends(get_db)):
    employee = db.get(Employee, account.employee_id)
    if not employee or not employee.active:
        raise HTTPException(403, "Employee profile is inactive")
    unit = db.get(OrgUnit, employee.org_unit_id) if employee.org_unit_id else None
    manager = db.get(Employee, employee.manager_id) if employee.manager_id else None
    tenant = db.get(Tenant, account.tenant_id)
    branding = db.get(TenantSettings, account.tenant_id)
    return {"company": {"id": tenant.id, "name": branding.legal_name or tenant.name if branding else tenant.name,
            "logo_url": branding.logo_url if branding else None,
            "primary_color": branding.primary_color if branding else "#111827",
            "secondary_color": branding.secondary_color if branding else "#D4AF37"},
            "employee": {"id": employee.id, "employee_number": employee.employee_number,
            "full_name": employee.full_name, "email": account.email, "phone": employee.phone,
            "department": unit.name if unit and unit.unit_type == "department" else None,
            "org_unit": unit.name if unit else None,
            "manager": manager.full_name if manager else None},
            "roles": account_roles(db, account.id)}


@app.get("/api/v1/portal/team")
def portal_team(account: UserAccount = Depends(current_account), db: Session = Depends(get_db)):
    employee = db.get(Employee, account.employee_id)
    if not employee or not employee.active:
        raise HTTPException(403, "Employee profile is inactive")
    if not _has_scoped_role(db, account, {"people_manager", "tenant_admin"}, employee.org_unit_id):
        raise HTTPException(403, "A scoped people_manager or tenant_admin role is required")
    reports = list(db.scalars(select(Employee).where(Employee.tenant_id == account.tenant_id,
        Employee.manager_id == employee.id, Employee.active.is_(True)).order_by(Employee.full_name)))
    return {"manager": employee.full_name, "direct_reports": [
        {"id": e.id, "employee_number": e.employee_number, "full_name": e.full_name,
         "email": e.email, "org_unit_id": e.org_unit_id} for e in reports]}


@app.post("/api/v1/auth/logout")
def logout(account: UserAccount = Depends(current_account), authorization: str | None = Header(default=None), db: Session = Depends(get_db)):
    import jwt
    claims = jwt.decode(authorization[7:], settings.jwt_secret, algorithms=["HS256"], issuer="ttle")
    session = db.get(AccountSession, claims["jti"])
    if session and session.account_id == account.id and not session.revoked_at:
        session.revoked_at = datetime.now(timezone.utc)
        db.commit()
    return {"status": "signed_out"}


@app.post("/api/v1/tenants/{tenant_id}/employees/{employee_id}/deactivate", dependencies=[Depends(require_management_key)])
def deactivate_employee(tenant_id: str, employee_id: str, db: Session = Depends(get_db)):
    employee = db.get(Employee, employee_id)
    if not employee or employee.tenant_id != tenant_id:
        raise HTTPException(404, "Employee not found in tenant")
    employee.active = False
    account = db.scalar(select(UserAccount).where(UserAccount.tenant_id == tenant_id, UserAccount.employee_id == employee_id))
    if account:
        account.status = "disabled"
        now = datetime.now(timezone.utc)
        for session in db.scalars(select(AccountSession).where(AccountSession.account_id == account.id, AccountSession.revoked_at.is_(None))):
            session.revoked_at = now
    db.commit()
    return {"employee_id": employee_id, "employee_status": "inactive", "account_status": "disabled" if account else None, "sessions_revoked": True}


@app.get("/api/v1/tenants/{tenant_id}/accounts", dependencies=[Depends(require_management_key)])
def list_accounts(tenant_id: str, db: Session = Depends(get_db)):
    if not db.get(Tenant, tenant_id):
        raise HTTPException(404, "Tenant not found")
    rows = db.execute(select(UserAccount, Employee).join(Employee, Employee.id == UserAccount.employee_id)
        .where(UserAccount.tenant_id == tenant_id).order_by(Employee.full_name)).all()
    return [{"account_id": a.id, "employee_id": e.id, "employee_number": e.employee_number,
        "full_name": e.full_name, "email": a.email, "status": a.status,
        "last_login_at": a.last_login_at, "roles": account_roles(db, a.id)} for a, e in rows]


@app.post("/api/v1/management/session", dependencies=[Depends(require_management_key)])
def management_session():
    return {"status": "authorized", "auth_mode": "transitional_bootstrap_key"}


@app.get("/api/v1/tenants", dependencies=[Depends(require_management_key)])
def list_tenants(db: Session = Depends(get_db)):
    tenants = list(db.scalars(select(Tenant).order_by(Tenant.name)))
    return [{"id": t.id, "name": t.name, "slug": t.slug, "active": t.active,
             "created_at": t.created_at} for t in tenants]


@app.get("/api/v1/tenants/{tenant_id}/settings", dependencies=[Depends(require_management_key)])
def get_tenant_settings(tenant_id: str, db: Session = Depends(get_db)):
    tenant = db.get(Tenant, tenant_id)
    if not tenant:
        raise HTTPException(404, "Tenant not found")
    row = db.get(TenantSettings, tenant_id)
    if not row:
        return {"tenant_id": tenant_id, "legal_name": tenant.name, "logo_url": None,
                "primary_color": "#111827", "secondary_color": "#D4AF37",
                "timezone": "UTC", "employee_portal_slug": tenant.slug}
    return {"tenant_id": tenant_id, "legal_name": row.legal_name or tenant.name,
            "logo_url": row.logo_url, "primary_color": row.primary_color,
            "secondary_color": row.secondary_color, "timezone": row.timezone,
            "employee_portal_slug": row.employee_portal_slug}


@app.get("/api/v1/tenants/{tenant_id}/org-units", dependencies=[Depends(require_management_key)])
def list_org_units(tenant_id: str, db: Session = Depends(get_db)):
    if not db.get(Tenant, tenant_id):
        raise HTTPException(404, "Tenant not found")
    rows = list(db.scalars(select(OrgUnit).where(OrgUnit.tenant_id == tenant_id).order_by(OrgUnit.unit_type, OrgUnit.name)))
    return [{"id": r.id, "parent_id": r.parent_id, "unit_type": r.unit_type,
             "code": r.code, "name": r.name, "active": r.active} for r in rows]


@app.get("/api/v1/tenants/{tenant_id}/employees", dependencies=[Depends(require_management_key)])
def list_employees(tenant_id: str, db: Session = Depends(get_db)):
    if not db.get(Tenant, tenant_id):
        raise HTTPException(404, "Tenant not found")
    rows = list(db.scalars(select(Employee).where(Employee.tenant_id == tenant_id).order_by(Employee.full_name)))
    return [{"id": e.id, "employee_number": e.employee_number, "full_name": e.full_name,
             "email": e.email, "phone": e.phone, "org_unit_id": e.org_unit_id,
             "manager_id": e.manager_id, "active": e.active} for e in rows]


@app.get("/api/v1/tenants/{tenant_id}/roles", dependencies=[Depends(require_management_key)])
def list_roles(tenant_id: str, db: Session = Depends(get_db)):
    if not db.get(Tenant, tenant_id):
        raise HTTPException(404, "Tenant not found")
    rows = list(db.scalars(select(Role).where(Role.tenant_id == tenant_id).order_by(Role.name)))
    return [{"id": r.id, "code": r.code, "name": r.name, "description": r.description} for r in rows]


@app.post("/api/v1/tenants/{tenant_id}/qr-identities/{qr_id}/revoke", dependencies=[Depends(require_management_key)])
def revoke_qr(tenant_id: str, qr_id: str, db: Session = Depends(get_db)):
    row = db.get(QRIdentity, qr_id)
    if not row or row.tenant_id != tenant_id:
        raise HTTPException(404, "QR identity not found")
    if row.status == "revoked":
        return {"id": row.id, "status": "revoked"}
    row.status = "revoked"
    db.commit()
    return {"id": row.id, "status": "revoked"}
