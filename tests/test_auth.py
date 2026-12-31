from datetime import timedelta

import pytest
from fastapi import HTTPException
from fastapi.security import HTTPAuthorizationCredentials
from fastapi.testclient import TestClient

from app.auth import create_access_token, verify_access_token
from app.dependencies import get_current_user, require_roles
from app.main import app


client = TestClient(app)


def test_login_with_valid_credentials():
    response = client.post(
        "/auth/login",
        json={
            "user_id": "C101",
            "password": "Customer@123",
        },
    )

    assert response.status_code == 200
    assert response.json()["token_type"] == "bearer"
    assert response.json()["access_token"]
    assert response.json()["expires_in"] == 1800


def test_login_with_invalid_password():
    response = client.post(
        "/auth/login",
        json={
            "user_id": "C101",
            "password": "WrongPassword123",
        },
    )

    assert response.status_code == 401


def test_login_with_unknown_user():
    response = client.post(
        "/auth/login",
        json={
            "user_id": "UNKNOWN101",
            "password": "Password@123",
        },
    )

    assert response.status_code == 401


def test_verify_valid_access_token():
    token = create_access_token(
        user_id="C101",
        role="customer",
    )

    payload = verify_access_token(token)

    assert payload is not None
    assert payload["sub"] == "C101"
    assert payload["role"] == "customer"


def test_verify_invalid_access_token():
    payload = verify_access_token("invalid-token")

    assert payload is None


def test_verify_expired_access_token():
    token = create_access_token(
        user_id="C101",
        role="customer",
        expires_delta=timedelta(seconds=-1),
    )

    payload = verify_access_token(token)

    assert payload is None


def test_get_current_user():
    token = create_access_token(
        user_id="C101",
        role="customer",
    )

    credentials = HTTPAuthorizationCredentials(
        scheme="Bearer",
        credentials=token,
    )

    user = get_current_user(credentials)

    assert user == {
        "user_id": "C101",
        "role": "customer",
    }


def test_get_current_user_with_invalid_token():
    credentials = HTTPAuthorizationCredentials(
        scheme="Bearer",
        credentials="invalid-token",
    )

    with pytest.raises(HTTPException) as error:
        get_current_user(credentials)

    assert error.value.status_code == 401


def test_agent_role_is_allowed():
    agent_checker = require_roles("agent")

    user = agent_checker(
        current_user={
            "user_id": "AGENT101",
            "role": "agent",
        }
    )

    assert user["role"] == "agent"


def test_customer_cannot_access_agent_resource():
    agent_checker = require_roles("agent")

    with pytest.raises(HTTPException) as error:
        agent_checker(
            current_user={
                "user_id": "C101",
                "role": "customer",
            }
        )

    assert error.value.status_code == 403


def test_agent_dashboard_without_token():
    response = client.get("/auth/agent-dashboard")

    assert response.status_code == 401


def test_customer_cannot_access_agent_dashboard():
    login_response = client.post(
        "/auth/login",
        json={
            "user_id": "C101",
            "password": "Customer@123",
        },
    )

    token = login_response.json()["access_token"]

    response = client.get(
        "/auth/agent-dashboard",
        headers={"Authorization": f"Bearer {token}"},
    )

    assert response.status_code == 403


def test_agent_can_access_agent_dashboard():
    login_response = client.post(
        "/auth/login",
        json={
            "user_id": "AGENT101",
            "password": "Agent@123",
        },
    )

    token = login_response.json()["access_token"]

    response = client.get(
        "/auth/agent-dashboard",
        headers={"Authorization": f"Bearer {token}"},
    )

    assert response.status_code == 200
    assert response.json()["user_id"] == "AGENT101"
    assert response.json()["role"] == "agent"
