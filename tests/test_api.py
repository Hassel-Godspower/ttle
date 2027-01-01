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
    second = client.post(f"/api/v1/tenants/{tenant_id}/events", json=event_body)
    assert first.status_code == 201
    assert second.status_code == 201
    assert first.json()["id"] == second.json()["id"]


def test_management_key_required():
    response = client.post("/api/v1/tenants", json={"name": "Blocked", "slug": "blocked"})
    assert response.status_code == 401
