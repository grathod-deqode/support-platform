from fastapi.testclient import TestClient

import app.storage as storage
from app.main import app

client = TestClient(app)


def get_headers(user_id="C101", password="Customer@123"):
    response = client.post(
        "/auth/login",
        json={
            "user_id": user_id,
            "password": password,
        },
    )

    token = response.json()["access_token"]

    return {"Authorization": f"Bearer {token}"}


def test_get_existing_order():
    response = client.get(
        "/orders/4512",
        headers=get_headers(),
    )

    assert response.status_code == 200

    data = response.json()

    assert data["order_number"] == "4512"
    assert data["customer_id"] == "C101"
    assert data["product_name"] == "Wireless Headphones"
    assert data["quantity"] == 1
    assert data["total_amount"] == "1200.00"
    assert data["order_status"] == "delivered"


def test_get_missing_order():
    response = client.get(
        "/orders/9999",
        headers=get_headers(),
    )

    assert response.status_code == 404
    assert response.json()["detail"] == "Order not found"


def test_customer_cannot_access_another_customers_order():
    original_customer_id = storage.orders["4512"].customer_id

    try:
        storage.orders["4512"].customer_id = "C999"

        response = client.get(
            "/orders/4512",
            headers=get_headers(),
        )

        assert response.status_code == 404
        assert response.json()["detail"] == "Order not found"

    finally:
        storage.orders["4512"].customer_id = original_customer_id


def test_agent_can_access_order():
    response = client.get(
        "/orders/4512",
        headers=get_headers("AGENT101", "Agent@123"),
    )

    assert response.status_code == 200


def test_admin_can_access_order():
    response = client.get(
        "/orders/4512",
        headers=get_headers("ADMIN101", "Admin@123"),
    )

    assert response.status_code == 200


def test_approver_cannot_access_order():
    response = client.get(
        "/orders/4512",
        headers=get_headers("APPROVER101", "Approver@123"),
    )

    assert response.status_code == 403


def test_order_access_without_token():
    response = client.get("/orders/4512")

    assert response.status_code == 401
