import pytest
from fastapi.testclient import TestClient

import app.storage as storage
from app.main import app
from app.storage import tickets, ticket_owners, ticket_status

client = TestClient(app)


@pytest.fixture(autouse=True)
def clear_ticket_storage():
    tickets.clear()
    ticket_status.clear()
    ticket_owners.clear()
    storage.idempotency_records.clear()
    storage.refund_idempotency_records.clear()
    storage.draft_idempotency_records.clear()
    storage.escalation_idempotency_records.clear()
    storage.feedback_idempotency_records.clear()
    storage.draft_jobs.clear()
    storage.draft_feedback.clear()
    storage.ticket_escalations.clear()
    storage.audit_logs.clear()
    storage.next_ticket_number = 1
    storage.next_draft_job_number = 1
    storage.next_feedback_number = 1
    storage.next_audit_number = 1


def get_token(user_id="C101", password="Customer@123"):
    response = client.post(
        "/auth/login",
        json={
            "user_id": user_id,
            "password": password,
        },
    )

    return response.json()["access_token"]


def get_headers(user_id="C101", password="Customer@123"):
    token = get_token(user_id, password)

    return {
        "Authorization": f"Bearer {token}",
        "Idempotency-Key": "default-test-key",
    }


def create_sample_ticket():
    return client.post(
        "/tickets",
        headers=get_headers(),
        json={
            "order_number": "4512",
            "message": "My product is damaged",
            "category": "refund",
        },
    )


def create_completed_draft():
    create_sample_ticket()

    response = client.post(
        "/tickets/T001/draft",
        headers=get_headers("AGENT101", "Agent@123"),
    )

    return response.json()["job_id"]


def test_create_ticket():
    response = create_sample_ticket()

    assert response.status_code == 201
    assert response.json()["ticket_id"] == "T001"
    assert response.json()["customer_id"] == "C101"
    assert response.json()["status"] == "open"


def test_create_ticket_uses_authenticated_customer_id():
    response = client.post(
        "/tickets",
        headers=get_headers(),
        json={
            "customer_id": "C999",
            "order_number": "4512",
            "message": "My product is damaged",
            "category": "refund",
        },
    )

    assert response.status_code == 201
    assert response.json()["customer_id"] == "C101"


def test_create_ticket_with_agent_role_is_forbidden():
    response = client.post(
        "/tickets",
        headers=get_headers("AGENT101", "Agent@123"),
        json={
            "order_number": "4512",
            "message": "My product is damaged",
            "category": "refund",
        },
    )

    assert response.status_code == 403


def test_create_ticket_for_another_customer_order():
    response = client.post(
        "/tickets",
        headers=get_headers(),
        json={
            "order_number": "9999",
            "message": "My product is damaged",
            "category": "refund",
        },
    )

    assert response.status_code == 404


def test_create_ticket_without_token():
    response = client.post(
        "/tickets",
        json={
            "order_number": "4512",
            "message": "My product is damaged",
            "category": "refund",
        },
    )

    assert response.status_code == 401


def test_create_ticket_with_same_idempotency_key_returns_same_ticket():
    headers = get_headers()
    headers["Idempotency-Key"] = "ticket-key-001"

    request_data = {
        "order_number": "4512",
        "message": "My product is damaged",
        "category": "refund",
    }

    first_response = client.post(
        "/tickets",
        headers=headers,
        json=request_data,
    )

    second_response = client.post(
        "/tickets",
        headers=headers,
        json=request_data,
    )

    assert first_response.status_code == 201
    assert second_response.status_code == 201
    assert first_response.json()["ticket_id"] == second_response.json()["ticket_id"]
    assert len(tickets) == 1


def test_create_ticket_with_same_key_and_different_request_returns_conflict():
    headers = get_headers()
    headers["Idempotency-Key"] = "ticket-key-002"

    first_response = client.post(
        "/tickets",
        headers=headers,
        json={
            "order_number": "4512",
            "message": "My product is damaged",
            "category": "refund",
        },
    )

    second_response = client.post(
        "/tickets",
        headers=headers,
        json={
            "order_number": "4512",
            "message": "I want to cancel my order",
            "category": "refund",
        },
    )

    assert first_response.status_code == 201
    assert second_response.status_code == 409
    assert len(tickets) == 1


def test_create_ticket_with_different_keys_creates_separate_tickets():
    first_headers = get_headers()
    first_headers["Idempotency-Key"] = "ticket-key-003"

    second_headers = get_headers()
    second_headers["Idempotency-Key"] = "ticket-key-004"

    request_data = {
        "order_number": "4512",
        "message": "My product is damaged",
        "category": "refund",
    }

    first_response = client.post(
        "/tickets",
        headers=first_headers,
        json=request_data,
    )

    second_response = client.post(
        "/tickets",
        headers=second_headers,
        json=request_data,
    )

    assert first_response.status_code == 201
    assert second_response.status_code == 201
    assert first_response.json()["ticket_id"] != second_response.json()["ticket_id"]
    assert len(tickets) == 2


def test_create_ticket_without_idempotency_key():
    headers = get_headers()
    headers.pop("Idempotency-Key")

    response = client.post(
        "/tickets",
        headers=headers,
        json={
            "order_number": "4512",
            "message": "My product is damaged",
            "category": "refund",
        },
    )

    assert response.status_code == 422


def test_list_tickets():
    create_sample_ticket()

    response = client.get(
        "/tickets",
        headers=get_headers("AGENT101", "Agent@123"),
    )

    assert response.status_code == 200
    assert response.json()["total"] == 1
    assert len(response.json()["tickets"]) == 1


def test_customer_cannot_list_all_tickets():
    create_sample_ticket()

    response = client.get(
        "/tickets",
        headers=get_headers(),
    )

    assert response.status_code == 403


def test_get_ticket_details():
    create_sample_ticket()

    response = client.get(
        "/tickets/T001",
        headers=get_headers(),
    )

    assert response.status_code == 200
    assert response.json()["ticket_id"] == "T001"


def test_customer_cannot_access_another_customers_ticket():
    create_sample_ticket()

    tickets["T001"].customer_id = "C999"

    response = client.get(
        "/tickets/T001",
        headers=get_headers(),
    )

    assert response.status_code == 404


def test_agent_can_access_ticket():
    create_sample_ticket()

    response = client.get(
        "/tickets/T001",
        headers=get_headers("AGENT101", "Agent@123"),
    )

    assert response.status_code == 200


def test_get_missing_ticket():
    response = client.get(
        "/tickets/T999",
        headers=get_headers(),
    )

    assert response.status_code == 404
    assert response.json()["detail"] == "Ticket not found"


def test_update_ticket_status():
    create_sample_ticket()

    response = client.patch(
        "/tickets/T001",
        headers=get_headers("AGENT101", "Agent@123"),
        json={"status": "resolved"},
    )

    assert response.status_code == 200
    assert response.json()["status"] == "resolved"


def test_customer_cannot_update_ticket():
    create_sample_ticket()

    response = client.patch(
        "/tickets/T001",
        headers=get_headers(),
        json={"status": "resolved"},
    )

    assert response.status_code == 403


def test_update_ticket_owner():
    create_sample_ticket()

    response = client.patch(
        "/tickets/T001",
        headers=get_headers("AGENT101", "Agent@123"),
        json={"owner_id": "AGENT101"},
    )

    assert response.status_code == 200
    assert response.json()["owner_id"] == "AGENT101"


def test_update_ticket_invalid_status():
    create_sample_ticket()

    response = client.patch(
        "/tickets/T001",
        headers=get_headers("AGENT101", "Agent@123"),
        json={"status": "invalid"},
    )

    assert response.status_code == 422


def test_update_missing_ticket():
    response = client.patch(
        "/tickets/T999",
        headers=get_headers("AGENT101", "Agent@123"),
        json={"status": "resolved"},
    )

    assert response.status_code == 404


def test_create_ticket_invalid_data():
    response = client.post(
        "/tickets",
        headers=get_headers(),
        json={
            "order_number": "4512",
            "message": "",
            "category": "refund",
        },
    )

    assert response.status_code == 422


def test_filter_tickets_by_customer():
    create_sample_ticket()

    response = client.get(
        "/tickets?customer_id=C101",
        headers=get_headers("AGENT101", "Agent@123"),
    )

    assert response.status_code == 200
    assert response.json()["total"] == 1


def test_filter_tickets_by_status():
    create_sample_ticket()

    response = client.get(
        "/tickets?status=open",
        headers=get_headers("AGENT101", "Agent@123"),
    )

    assert response.status_code == 200
    assert response.json()["total"] == 1


def test_create_draft_job():
    create_sample_ticket()

    response = client.post(
        "/tickets/T001/draft",
        headers=get_headers("AGENT101", "Agent@123"),
    )

    assert response.status_code == 202

    data = response.json()

    assert data["job_id"] == "DJ001"
    assert data["ticket_id"] == "T001"
    assert data["status"] == "queued"


def test_create_draft_with_same_key_returns_same_job():
    create_sample_ticket()

    headers = get_headers("AGENT101", "Agent@123")
    headers["Idempotency-Key"] = "draft-key-001"

    first_response = client.post(
        "/tickets/T001/draft",
        headers=headers,
    )

    second_response = client.post(
        "/tickets/T001/draft",
        headers=headers,
    )

    assert first_response.status_code == 202
    assert second_response.status_code == 202
    assert first_response.json()["job_id"] == second_response.json()["job_id"]
    assert len(storage.draft_jobs) == 1


def test_create_draft_with_same_key_for_different_ticket_returns_conflict():
    first_ticket = client.post(
        "/tickets",
        headers={
            **get_headers(),
            "Idempotency-Key": "ticket-for-draft-001",
        },
        json={
            "order_number": "4512",
            "message": "First ticket issue",
            "category": "refund",
        },
    )

    second_ticket = client.post(
        "/tickets",
        headers={
            **get_headers(),
            "Idempotency-Key": "ticket-for-draft-002",
        },
        json={
            "order_number": "4512",
            "message": "Second ticket issue",
            "category": "refund",
        },
    )

    assert first_ticket.status_code == 201
    assert second_ticket.status_code == 201

    headers = get_headers("AGENT101", "Agent@123")
    headers["Idempotency-Key"] = "draft-key-002"

    first_response = client.post(
        "/tickets/T001/draft",
        headers=headers,
    )

    second_response = client.post(
        "/tickets/T002/draft",
        headers=headers,
    )

    assert first_response.status_code == 202
    assert second_response.status_code == 409
    assert len(storage.draft_jobs) == 1


def test_create_draft_with_different_keys_creates_separate_jobs():
    create_sample_ticket()

    first_headers = get_headers("AGENT101", "Agent@123")
    first_headers["Idempotency-Key"] = "draft-key-003"

    second_headers = get_headers("AGENT101", "Agent@123")
    second_headers["Idempotency-Key"] = "draft-key-004"

    first_response = client.post(
        "/tickets/T001/draft",
        headers=first_headers,
    )

    second_response = client.post(
        "/tickets/T001/draft",
        headers=second_headers,
    )

    assert first_response.status_code == 202
    assert second_response.status_code == 202
    assert first_response.json()["job_id"] != second_response.json()["job_id"]
    assert len(storage.draft_jobs) == 2


def test_create_draft_without_idempotency_key():
    create_sample_ticket()

    headers = get_headers("AGENT101", "Agent@123")
    headers.pop("Idempotency-Key")

    response = client.post(
        "/tickets/T001/draft",
        headers=headers,
    )

    assert response.status_code == 422


def test_customer_cannot_create_draft_job():
    create_sample_ticket()

    response = client.post(
        "/tickets/T001/draft",
        headers=get_headers(),
    )

    assert response.status_code == 403


def test_draft_job_completes_successfully():
    create_sample_ticket()

    create_response = client.post(
        "/tickets/T001/draft",
        headers=get_headers("AGENT101", "Agent@123"),
    )

    job_id = create_response.json()["job_id"]

    response = client.get(
        f"/drafts/{job_id}",
        headers=get_headers("AGENT101", "Agent@123"),
    )

    assert response.status_code == 200

    data = response.json()

    assert data["job_id"] == job_id
    assert data["ticket_id"] == "T001"
    assert data["status"] == "completed"
    assert "My product is damaged" in data["draft"]
    assert data["error"] is None


def test_draft_job_contains_customer_message():
    create_sample_ticket()

    create_response = client.post(
        "/tickets/T001/draft",
        headers=get_headers("AGENT101", "Agent@123"),
    )

    job_id = create_response.json()["job_id"]

    response = client.get(
        f"/drafts/{job_id}",
        headers=get_headers("AGENT101", "Agent@123"),
    )

    assert response.status_code == 200
    assert "damaged" in response.json()["draft"]


def test_customer_cannot_view_draft_job():
    create_sample_ticket()

    create_response = client.post(
        "/tickets/T001/draft",
        headers=get_headers("AGENT101", "Agent@123"),
    )

    job_id = create_response.json()["job_id"]

    response = client.get(
        f"/drafts/{job_id}",
        headers=get_headers(),
    )

    assert response.status_code == 403


def test_create_draft_for_missing_ticket():
    response = client.post(
        "/tickets/T999/draft",
        headers=get_headers("AGENT101", "Agent@123"),
    )

    assert response.status_code == 404
    assert response.json()["detail"] == "Ticket not found"


def test_get_missing_draft_job():
    response = client.get(
        "/drafts/DJ999",
        headers=get_headers("AGENT101", "Agent@123"),
    )

    assert response.status_code == 404
    assert response.json()["detail"] == "Draft job not found"


def test_escalate_ticket_successfully():
    create_sample_ticket()

    response = client.post(
        "/tickets/T001/escalate",
        headers=get_headers("AGENT101", "Agent@123"),
        json={
            "assigned_to": "AGENT101",
            "team": "refund_support",
            "reason": "Customer refund issue requires senior review",
        },
    )

    assert response.status_code == 201

    data = response.json()

    assert data["ticket_id"] == "T001"
    assert data["assigned_to"] == "AGENT101"
    assert data["team"] == "refund_support"
    assert data["status"] == "escalated"

    assert ticket_status["T001"] == "escalated"
    assert ticket_owners["T001"] == "AGENT101"


def test_customer_cannot_escalate_ticket():
    create_sample_ticket()

    response = client.post(
        "/tickets/T001/escalate",
        headers=get_headers(),
        json={
            "assigned_to": "AGENT101",
            "team": "refund_support",
            "reason": "Requires senior review",
        },
    )

    assert response.status_code == 403


def test_escalate_missing_ticket():
    response = client.post(
        "/tickets/T999/escalate",
        headers=get_headers("AGENT101", "Agent@123"),
        json={
            "assigned_to": "AGENT101",
            "team": "refund_support",
            "reason": "Requires senior review",
        },
    )

    assert response.status_code == 404
    assert response.json()["detail"] == "Ticket not found"


def test_escalate_ticket_twice():
    create_sample_ticket()

    headers = get_headers("AGENT101", "Agent@123")
    headers["Idempotency-Key"] = "escalation-key-001"

    request_data = {
        "assigned_to": "AGENT101",
        "team": "refund_support",
        "reason": "Requires senior review",
    }

    first_response = client.post(
        "/tickets/T001/escalate",
        headers=headers,
        json=request_data,
    )

    second_response = client.post(
        "/tickets/T001/escalate",
        headers=headers,
        json=request_data,
    )

    assert first_response.status_code == 201
    assert second_response.status_code == 201

    assert first_response.json() == second_response.json()
    assert len(storage.ticket_escalations) == 1
    assert len(storage.escalation_idempotency_records) == 1


def test_escalate_ticket_same_key_different_request_returns_conflict():
    create_sample_ticket()

    headers = get_headers("AGENT101", "Agent@123")
    headers["Idempotency-Key"] = "escalation-key-002"

    first_response = client.post(
        "/tickets/T001/escalate",
        headers=headers,
        json={
            "assigned_to": "AGENT101",
            "team": "refund_support",
            "reason": "Requires senior review",
        },
    )

    second_response = client.post(
        "/tickets/T001/escalate",
        headers=headers,
        json={
            "assigned_to": "AGENT101",
            "team": "technical_support",
            "reason": "Different escalation reason",
        },
    )

    assert first_response.status_code == 201
    assert second_response.status_code == 409
    assert len(storage.ticket_escalations) == 1


def test_escalate_ticket_with_different_key_returns_conflict():
    create_sample_ticket()

    first_headers = get_headers("AGENT101", "Agent@123")
    first_headers["Idempotency-Key"] = "escalation-key-003"

    second_headers = get_headers("AGENT101", "Agent@123")
    second_headers["Idempotency-Key"] = "escalation-key-004"

    request_data = {
        "assigned_to": "AGENT101",
        "team": "refund_support",
        "reason": "Requires senior review",
    }

    first_response = client.post(
        "/tickets/T001/escalate",
        headers=first_headers,
        json=request_data,
    )

    second_response = client.post(
        "/tickets/T001/escalate",
        headers=second_headers,
        json=request_data,
    )

    assert first_response.status_code == 201
    assert second_response.status_code == 409
    assert second_response.json()["detail"] == "Ticket is already escalated"
    assert len(storage.ticket_escalations) == 1


def test_escalate_ticket_without_idempotency_key():
    create_sample_ticket()

    headers = get_headers("AGENT101", "Agent@123")
    headers.pop("Idempotency-Key")

    response = client.post(
        "/tickets/T001/escalate",
        headers=headers,
        json={
            "assigned_to": "AGENT101",
            "team": "refund_support",
            "reason": "Requires senior review",
        },
    )

    assert response.status_code == 422


def test_submit_accepted_draft_feedback():
    job_id = create_completed_draft()

    response = client.post(
        f"/drafts/{job_id}/feedback",
        headers=get_headers("AGENT101", "Agent@123"),
        json={
            "status": "accepted",
            "comments": "Draft looks good",
        },
    )

    assert response.status_code == 201

    data = response.json()

    assert data["job_id"] == job_id
    assert data["ticket_id"] == "T001"
    assert data["status"] == "accepted"
    assert data["comments"] == "Draft looks good"


def test_submit_edited_draft_feedback():
    job_id = create_completed_draft()

    edited_text = "Dear Customer, your refund is being processed."

    response = client.post(
        f"/drafts/{job_id}/feedback",
        headers=get_headers("AGENT101", "Agent@123"),
        json={
            "status": "edited",
            "edited_draft": edited_text,
            "comments": "Updated the response",
        },
    )

    assert response.status_code == 201
    assert response.json()["status"] == "edited"
    assert response.json()["edited_draft"] == edited_text


def test_submit_rejected_draft_feedback():
    job_id = create_completed_draft()

    response = client.post(
        f"/drafts/{job_id}/feedback",
        headers=get_headers("AGENT101", "Agent@123"),
        json={
            "status": "rejected",
            "comments": "Draft does not address the issue",
        },
    )

    assert response.status_code == 201
    assert response.json()["status"] == "rejected"


def test_feedback_for_missing_draft_job():
    response = client.post(
        "/drafts/DJ999/feedback",
        headers=get_headers("AGENT101", "Agent@123"),
        json={"status": "accepted"},
    )

    assert response.status_code == 404
    assert response.json()["detail"] == "Draft job not found"


def test_feedback_for_incomplete_draft_job():
    create_sample_ticket()

    create_response = client.post(
        "/tickets/T001/draft",
        headers=get_headers("AGENT101", "Agent@123"),
    )

    job_id = create_response.json()["job_id"]
    storage.draft_jobs[job_id]["status"] = "processing"

    response = client.post(
        f"/drafts/{job_id}/feedback",
        headers=get_headers("AGENT101", "Agent@123"),
        json={"status": "accepted"},
    )

    assert response.status_code == 409
    assert "completed draft jobs" in response.json()["detail"]


def test_submit_feedback_twice():
    job_id = create_completed_draft()

    headers = get_headers("AGENT101", "Agent@123")
    headers["Idempotency-Key"] = "feedback-key-001"

    request_data = {"status": "accepted"}

    first_response = client.post(
        f"/drafts/{job_id}/feedback",
        headers=headers,
        json=request_data,
    )

    second_response = client.post(
        f"/drafts/{job_id}/feedback",
        headers=headers,
        json=request_data,
    )

    assert first_response.status_code == 201
    assert second_response.status_code == 201
    assert first_response.json() == second_response.json()
    assert len(storage.draft_feedback) == 1
    assert len(storage.feedback_idempotency_records) == 1


def test_feedback_same_key_different_request_returns_conflict():
    job_id = create_completed_draft()

    headers = get_headers("AGENT101", "Agent@123")
    headers["Idempotency-Key"] = "feedback-key-002"

    first_response = client.post(
        f"/drafts/{job_id}/feedback",
        headers=headers,
        json={"status": "accepted"},
    )

    second_response = client.post(
        f"/drafts/{job_id}/feedback",
        headers=headers,
        json={
            "status": "rejected",
            "comments": "Different feedback",
        },
    )

    assert first_response.status_code == 201
    assert second_response.status_code == 409
    assert len(storage.draft_feedback) == 1


def test_feedback_with_different_key_returns_conflict():
    job_id = create_completed_draft()

    first_headers = get_headers("AGENT101", "Agent@123")
    first_headers["Idempotency-Key"] = "feedback-key-003"

    second_headers = get_headers("AGENT101", "Agent@123")
    second_headers["Idempotency-Key"] = "feedback-key-004"

    request_data = {"status": "accepted"}

    first_response = client.post(
        f"/drafts/{job_id}/feedback",
        headers=first_headers,
        json=request_data,
    )

    second_response = client.post(
        f"/drafts/{job_id}/feedback",
        headers=second_headers,
        json=request_data,
    )

    assert first_response.status_code == 201
    assert second_response.status_code == 409
    assert second_response.json()["detail"] == (
        "Feedback has already been submitted for this draft"
    )
    assert len(storage.draft_feedback) == 1


def test_feedback_without_idempotency_key():
    job_id = create_completed_draft()

    headers = get_headers("AGENT101", "Agent@123")
    headers.pop("Idempotency-Key")

    response = client.post(
        f"/drafts/{job_id}/feedback",
        headers=headers,
        json={"status": "accepted"},
    )

    assert response.status_code == 422


def test_edited_feedback_requires_edited_draft():
    job_id = create_completed_draft()

    response = client.post(
        f"/drafts/{job_id}/feedback",
        headers=get_headers("AGENT101", "Agent@123"),
        json={"status": "edited"},
    )

    assert response.status_code == 422
