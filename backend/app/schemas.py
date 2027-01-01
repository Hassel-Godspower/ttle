from datetime import datetime
from pydantic import BaseModel, ConfigDict, Field


class TenantCreate(BaseModel):
    name: str = Field(min_length=2, max_length=180)
    slug: str = Field(pattern=r"^[a-z0-9]+(?:-[a-z0-9]+)*$", max_length=80)


class TenantRead(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    id: str
    name: str
    slug: str
    active: bool


class QRCreate(BaseModel):
    subject_type: str = Field(min_length=2, max_length=40)
    subject_id: str = Field(min_length=1, max_length=80)
    issued_by: str = Field(min_length=1, max_length=80)


class QRRead(BaseModel):
    id: str
    tenant_id: str
    public_id: str
    subject_type: str
    subject_id: str
    status: str
    resolver_url: str


class EventCreate(BaseModel):
    event_type: str = Field(min_length=2, max_length=80)
    subject_type: str = Field(min_length=2, max_length=40)
    subject_id: str = Field(min_length=1, max_length=80)
    actor_id: str = Field(min_length=1, max_length=80)
    event_time: datetime
    idempotency_key: str = Field(min_length=8, max_length=120)
    correlation_id: str | None = Field(default=None, max_length=80)
    payload: dict = Field(default_factory=dict)
    source: str = Field(default="api", max_length=40)


class EventRead(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    id: str
    tenant_id: str
    event_type: str
    subject_type: str
    subject_id: str
    actor_id: str
    event_time: datetime
    recorded_at: datetime
    idempotency_key: str
    correlation_id: str | None
    payload: dict
    source: str
