from datetime import datetime, timezone
from uuid import uuid4
import secrets
from fastapi import Depends, FastAPI, HTTPException, status
from sqlalchemy import select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session
from backend.app.core.config import get_settings
from backend.app.db import Base, engine, get_db
from backend.app.models import Tenant, QRIdentity, OperationalEvent
from backend.app.schemas import TenantCreate, TenantRead, QRCreate, QRRead, EventCreate, EventRead
from backend.app.security import require_management_key

settings = get_settings()
app = FastAPI(title=settings.service_name, version="0.1.0", description="TTLE foundation API. Bootstrap endpoints are management-key protected; production identity integration is required before deployment.")
Base.metadata.create_all(bind=engine)


@app.get("/health")
def health():
    return {"status": "ok", "service": "ttle-foundation", "version": "0.1.0"}


@app.post("/api/v1/tenants", response_model=TenantRead, status_code=201, dependencies=[Depends(require_management_key)])
def create_tenant(body: TenantCreate, db: Session = Depends(get_db)):
    tenant = Tenant(id=str(uuid4()), name=body.name, slug=body.slug)
    db.add(tenant)
    try:
        db.commit()
    except IntegrityError:
        db.rollback()
        raise HTTPException(status_code=409, detail="Tenant slug already exists")
    db.refresh(tenant)
    return tenant


@app.post("/api/v1/tenants/{tenant_id}/qr-identities", response_model=QRRead, status_code=201, dependencies=[Depends(require_management_key)])
def issue_qr(tenant_id: str, body: QRCreate, db: Session = Depends(get_db)):
    tenant = db.get(Tenant, tenant_id)
    if not tenant or not tenant.active:
        raise HTTPException(status_code=404, detail="Active tenant not found")
    public_id = secrets.token_urlsafe(32)
    record = QRIdentity(id=str(uuid4()), tenant_id=tenant_id, public_id=public_id, subject_type=body.subject_type, subject_id=body.subject_id, issued_by=body.issued_by)
    db.add(record)
    db.commit()
    return QRRead(id=record.id, tenant_id=tenant_id, public_id=public_id, subject_type=body.subject_type, subject_id=body.subject_id, status=record.status, resolver_url=f"{settings.public_base_url}/q/{public_id}")


@app.get("/q/{public_id}")
def resolve_qr(public_id: str, db: Session = Depends(get_db)):
    record = db.scalar(select(QRIdentity).where(QRIdentity.public_id == public_id, QRIdentity.status == "active"))
    if not record:
        raise HTTPException(status_code=404, detail="QR identity is unknown, inactive, or revoked")
    return {"status": "active", "subject_type": record.subject_type, "subject_id": record.subject_id, "tenant_id": record.tenant_id, "message": "Resolution is not authentication or authorization."}


@app.post("/api/v1/tenants/{tenant_id}/events", response_model=EventRead, status_code=201, dependencies=[Depends(require_management_key)])
def ingest_event(tenant_id: str, body: EventCreate, db: Session = Depends(get_db)):
    tenant = db.get(Tenant, tenant_id)
    if not tenant or not tenant.active:
        raise HTTPException(status_code=404, detail="Active tenant not found")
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
        raise HTTPException(status_code=409, detail="Event conflict")
    db.refresh(event)
    return event


@app.get("/api/v1/tenants/{tenant_id}/events", response_model=list[EventRead], dependencies=[Depends(require_management_key)])
def list_events(tenant_id: str, db: Session = Depends(get_db)):
    if not db.get(Tenant, tenant_id):
        raise HTTPException(status_code=404, detail="Tenant not found")
    return list(db.scalars(select(OperationalEvent).where(OperationalEvent.tenant_id == tenant_id).order_by(OperationalEvent.recorded_at)))
