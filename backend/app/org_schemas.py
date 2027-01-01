from pydantic import BaseModel, ConfigDict, EmailStr, Field
from typing import Literal

class TenantSettingsIn(BaseModel):
    legal_name: str | None = Field(default=None, max_length=200)
    logo_url: str | None = Field(default=None, max_length=500)
    primary_color: str = Field(default="#111827", pattern=r"^#[0-9A-Fa-f]{6}$")
    secondary_color: str = Field(default="#D4AF37", pattern=r"^#[0-9A-Fa-f]{6}$")
    timezone: str = "UTC"
    employee_portal_slug: str = Field(min_length=3, max_length=100, pattern=r"^[a-z0-9-]+$")

class OrgUnitIn(BaseModel):
    unit_type: Literal["department", "facility", "team"]
    code: str = Field(min_length=2, max_length=40)
    name: str = Field(min_length=2, max_length=160)
    parent_id: str | None = None

class EmployeeIn(BaseModel):
    employee_number: str = Field(min_length=1, max_length=60)
    full_name: str = Field(min_length=2, max_length=180)
    email: EmailStr
    phone: str | None = None
    org_unit_id: str | None = None
    manager_id: str | None = None

class RoleIn(BaseModel):
    code: str = Field(min_length=2, max_length=60, pattern=r"^[a-z][a-z0-9_]*$")
    name: str = Field(min_length=2, max_length=120)
    description: str | None = None

class RoleGrantIn(BaseModel):
    role_id: str
    scope_type: Literal["tenant", "department", "facility", "team", "assignment"] = "tenant"
    scope_id: str | None = None

class ActivateIn(BaseModel):
    token: str = Field(min_length=40, max_length=200)
    password: str = Field(min_length=12, max_length=128)

class LoginIn(BaseModel):
    tenant_slug: str
    email: EmailStr
    password: str
