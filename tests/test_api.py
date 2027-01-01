import os
os.environ["TTLE_DATABASE_URL"] = "sqlite:///./test-ttle.db"
os.environ["TTLE_MANAGEMENT_API_KEY"] = "test-secret"
os.environ["TTLE_PUBLIC_BASE_URL"] = "http://testserver"

from fastapi.testclient import TestClient
from backend.app.main import app
from backend.app.db import Base, engine

Base.metadata.drop_all(bind=engine)
Base.metadata.create_all(bind=engine)
client = TestClient(app)
HEADERS = {"X-TTLE-Management-Key": "test-secret"}


def test_health_and_tenant_qr_event_flow():
    assert client.get("/health").json()["status"] == "ok"
    tenant = client.post("/api/v1/tenants", headers=HEADERS, json={"name": "Example Logistics", "slug": "example-logistics"})
    assert tenant.status_code == 201
    tenant_id = tenant.json()["id"]
    qr = client.post(f"/api/v1/tenants/{tenant_id}/qr-identities", headers=HEADERS, json={"subject_type": "consignment", "subject_id": "CON-1001", "issued_by": "admin-1"})
    assert qr.status_code == 201
    resolved = client.get("/q/" + qr.json()["public_id"])
    assert resolved.status_code == 200
    event_body = {"event_type": "consignment.received", "subject_type": "consignment", "subject_id": "CON-1001", "actor_id": "worker-1", "event_time": "2027-01-01T09:00:00Z", "idempotency_key": "receive-CON-1001-001", "payload": {"facility": "WH-01"}}
    first = client.post(f"/api/v1/tenants/{tenant_id}/events", headers=HEADERS, json=event_body)
    second = client.post(f"/api/v1/tenants/{tenant_id}/events", headers=HEADERS, json=event_body)
    assert first.status_code == 201
    assert second.status_code == 201
    assert first.json()["id"] == second.json()["id"]


def test_management_key_required():
    response = client.post("/api/v1/tenants", json={"name": "Blocked", "slug": "blocked"})
    assert response.status_code == 401


def test_org_employee_invitation_activation_and_login():
    from urllib.parse import urlparse, parse_qs
    tenant = client.post("/api/v1/tenants", headers=HEADERS, json={"name": "TTLE Test Org", "slug": "ttle-test-org"})
    assert tenant.status_code == 201
    tenant_id = tenant.json()["id"]
    settings = client.put(f"/api/v1/tenants/{tenant_id}/settings", headers=HEADERS, json={
        "legal_name": "TTLE Test Org Ltd", "primary_color": "#123456",
        "secondary_color": "#D4AF37", "timezone": "Africa/Lagos",
        "employee_portal_slug": "ttle-test-org"
    })
    assert settings.status_code == 200
    unit = client.post(f"/api/v1/tenants/{tenant_id}/org-units", headers=HEADERS, json={
        "unit_type": "department", "code": "OPS", "name": "Operations"
    })
    assert unit.status_code == 201
    employee = client.post(f"/api/v1/tenants/{tenant_id}/employees", headers=HEADERS, json={
        "employee_number": "EMP-001", "full_name": "Test Employee",
        "email": "employee@example.com", "org_unit_id": unit.json()["id"]
    })
    assert employee.status_code == 201
    role = client.post(f"/api/v1/tenants/{tenant_id}/roles", headers=HEADERS, json={
        "code": "warehouse_operator", "name": "Warehouse Operator"
    })
    assert role.status_code == 201
    invite = client.post(f"/api/v1/tenants/{tenant_id}/employees/{employee.json()['id']}/invite", headers=HEADERS)
    assert invite.status_code == 201
    token = parse_qs(urlparse(invite.json()["activation_url"]).query)["token"][0]
    activation = client.post("/api/v1/accounts/activate", json={"token": token, "password": "A-Long-Strong-Passphrase-2027"})
    assert activation.status_code == 200
    assert client.post("/api/v1/accounts/activate", json={"token": token, "password": "Another-Strong-Passphrase-2027"}).status_code == 400
    login = client.post("/api/v1/auth/login", json={
        "tenant_slug": "ttle-test-org", "email": "employee@example.com",
        "password": "A-Long-Strong-Passphrase-2027"
    })
    assert login.status_code == 200
    profile = client.get("/api/v1/me", headers={"Authorization": "Bearer " + login.json()["access_token"]})
    assert profile.status_code == 200
    assert profile.json()["full_name"] == "Test Employee"
    grant = client.post(f"/api/v1/tenants/{tenant_id}/accounts/{login.json()['account_id']}/roles",
        headers=HEADERS, json={"role_id": role.json()["id"], "scope_type": "department", "scope_id": unit.json()["id"]})
    assert grant.status_code == 201


def test_employee_portal_session_logout_and_deactivation():
    from urllib.parse import urlparse, parse_qs
    tenant = client.post("/api/v1/tenants", headers=HEADERS, json={"name": "Portal Org", "slug": "portal-org"}).json()
    tid = tenant["id"]
    client.put(f"/api/v1/tenants/{tid}/settings", headers=HEADERS, json={
        "legal_name": "Portal Org Ltd", "primary_color": "#112233",
        "secondary_color": "#D4AF37", "timezone": "Africa/Lagos",
        "employee_portal_slug": "portal-org"
    })
    branding = client.get("/api/v1/portal/portal-org/branding")
    assert branding.status_code == 200 and branding.json()["company_name"] == "Portal Org Ltd"
    emp = client.post(f"/api/v1/tenants/{tid}/employees", headers=HEADERS, json={
        "employee_number": "P-001", "full_name": "Portal Employee", "email": "portal@example.com"
    }).json()
    invitation = client.post(f"/api/v1/tenants/{tid}/employees/{emp['id']}/invite", headers=HEADERS).json()
    assert invitation["activation_url"].startswith("http://localhost:3000/portal/portal-org/activate?token=")
    token = parse_qs(urlparse(invitation["activation_url"]).query)["token"][0]
    assert client.post("/api/v1/accounts/activate", json={"token": token, "password": "Portal-Employee-Strong-2027"}).status_code == 200
    auth = client.post("/api/v1/auth/login", json={"tenant_slug": "portal-org", "email": "portal@example.com", "password": "Portal-Employee-Strong-2027"}).json()
    headers = {"Authorization": "Bearer " + auth["access_token"]}
    assert client.get("/api/v1/portal/me", headers=headers).status_code == 200
    assert client.get("/api/v1/portal/team", headers=headers).status_code == 403
    assert client.post("/api/v1/auth/logout", headers=headers).status_code == 200
    assert client.get("/api/v1/portal/me", headers=headers).status_code == 401

    auth2 = client.post("/api/v1/auth/login", json={"tenant_slug": "portal-org", "email": "portal@example.com", "password": "Portal-Employee-Strong-2027"}).json()
    headers2 = {"Authorization": "Bearer " + auth2["access_token"]}
    assert client.post(f"/api/v1/tenants/{tid}/employees/{emp['id']}/deactivate", headers=HEADERS).status_code == 200
    assert client.get("/api/v1/portal/me", headers=headers2).status_code == 401



def test_deactivated_tenant_invalidates_existing_employee_session():
    from urllib.parse import urlparse, parse_qs
    from backend.app.db import SessionLocal
    from backend.app.models import Tenant

    tenant = client.post(
        "/api/v1/tenants", headers=HEADERS,
        json={"name": "Tenant Shutdown Org", "slug": "tenant-shutdown-org"}
    ).json()
    tid = tenant["id"]
    employee = client.post(
        f"/api/v1/tenants/{tid}/employees", headers=HEADERS,
        json={"employee_number": "TS-001", "full_name": "Tenant User", "email": "tenant-user@example.com"}
    ).json()
    invitation = client.post(
        f"/api/v1/tenants/{tid}/employees/{employee['id']}/invite", headers=HEADERS
    ).json()
    token = parse_qs(urlparse(invitation["activation_url"]).query)["token"][0]
    assert client.post(
        "/api/v1/accounts/activate",
        json={"token": token, "password": "Tenant-User-Strong-2027"}
    ).status_code == 200
    auth = client.post("/api/v1/auth/login", json={
        "tenant_slug": "tenant-shutdown-org", "email": "tenant-user@example.com",
        "password": "Tenant-User-Strong-2027"
    }).json()
    headers = {"Authorization": "Bearer " + auth["access_token"]}
    assert client.get("/api/v1/me", headers=headers).status_code == 200

    with SessionLocal() as db:
        customer = db.get(Tenant, tid)
        customer.active = False
        db.commit()

    assert client.get("/api/v1/me", headers=headers).status_code == 401


def test_management_console_endpoints_and_authorization():
    denied = client.get("/api/v1/tenants")
    assert denied.status_code == 401
    authorized = client.post("/api/v1/management/session", headers=HEADERS)
    assert authorized.status_code == 200
    tenant = client.post("/api/v1/tenants", headers=HEADERS, json={
        "name": "Console Customer", "slug": "console-customer"
    })
    assert tenant.status_code == 201
    tenant_id = tenant.json()["id"]
    listed = client.get("/api/v1/tenants", headers=HEADERS)
    assert any(row["id"] == tenant_id for row in listed.json())
    settings = client.get(f"/api/v1/tenants/{tenant_id}/settings", headers=HEADERS)
    assert settings.status_code == 200
    assert settings.json()["employee_portal_slug"] == "console-customer"
    updated = client.put(f"/api/v1/tenants/{tenant_id}/settings", headers=HEADERS, json={
        "legal_name": "Console Customer Limited", "logo_url": None,
        "primary_color": "#102030", "secondary_color": "#D4AF37",
        "timezone": "Africa/Lagos", "employee_portal_slug": "console-customer"
    })
    assert updated.status_code == 200
    assert updated.json()["portal_url"].startswith("http://localhost:3000/portal/")
    assert client.get(f"/api/v1/tenants/{tenant_id}/org-units", headers=HEADERS).json() == []
    assert client.get(f"/api/v1/tenants/{tenant_id}/employees", headers=HEADERS).json() == []
    assert client.get(f"/api/v1/tenants/{tenant_id}/roles", headers=HEADERS).json() == []
