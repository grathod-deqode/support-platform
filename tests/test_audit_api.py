from fastapi.testclient import TestClient

from app.main import app
from app.storage import create_audit_log


client = TestClient(app)


def get_headers(user_id, password):
    response = client.post(
        "/auth/login",
        json={
            "user_id": user_id,
            "password": password,
        },
    )

    assert response.status_code == 200

    token = response.json()["access_token"]

    return {"Authorization": f"Bearer {token}"}


def test_admin_can_access_audit_logs():
    create_audit_log(
        user_id="AGENT101",
        action="ticket_created",
        resource="ticket",
        resource_id="T-AUDIT-TEST",
    )

    response = client.get(
        "/audit",
        headers=get_headers("ADMIN101", "Admin@123"),
    )

    assert response.status_code == 200

    data = response.json()

    assert isinstance(data, list)
    assert any(log["resource_id"] == "T-AUDIT-TEST" for log in data)


def test_customer_cannot_access_audit_logs():
    response = client.get(
        "/audit",
        headers=get_headers("C101", "Customer@123"),
    )

    assert response.status_code == 403


def test_agent_cannot_access_audit_logs():
    response = client.get(
        "/audit",
        headers=get_headers("AGENT101", "Agent@123"),
    )

    assert response.status_code == 403


def test_approver_cannot_access_audit_logs():
    response = client.get(
        "/audit",
        headers=get_headers("APPROVER101", "Approver@123"),
    )

    assert response.status_code == 403


def test_audit_access_without_token():
    response = client.get("/audit")

    assert response.status_code == 401
