from fastapi.testclient import TestClient
from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.main import app
from database.models import RefundProposalModel

client = TestClient(app)


def get_headers(user_id="AGENT101", password="Agent@123"):
    response = client.post(
        "/auth/login",
        json={
            "user_id": user_id,
            "password": password,
        },
    )

    token = response.json()["access_token"]

    return {
        "Authorization": f"Bearer {token}",
        "Idempotency-Key": "default-refund-test-key",
    }


def refund_request(order_number="4512"):
    return {
        "order_number": order_number,
        "product_category": "electronics",
        "purchase_date": "2026-12-20T10:00:00",
        "request_date": "2026-12-25T10:00:00",
        "reason": "faulty",
    }


def create_test_proposal():
    return client.post(
        "/refunds/proposals",
        headers=get_headers(),
        json=refund_request(),
    )


def get_proposal_count(db_session: Session) -> int:
    return db_session.scalar(select(func.count()).select_from(RefundProposalModel))


def test_faulty_product_refund_check():
    response = client.post(
        "/refunds/check",
        headers=get_headers(),
        json=refund_request(),
    )

    assert response.status_code == 200

    data = response.json()

    assert data["eligible"] is True
    assert data["amount"] == "1200.00"
    assert data["currency"] == "INR"
    assert data["requires_manual_review"] is False


def test_refund_check_with_expired_policy():
    request_data = refund_request()
    request_data["request_date"] = "2027-01-05T10:00:00"

    response = client.post(
        "/refunds/check",
        headers=get_headers(),
        json=request_data,
    )

    assert response.status_code == 200

    data = response.json()

    assert data["eligible"] is False
    assert data["amount"] == "0.00"
    assert data["requires_manual_review"] is True


def test_refund_check_missing_order():
    response = client.post(
        "/refunds/check",
        headers=get_headers(),
        json=refund_request("9999"),
    )

    assert response.status_code == 404
    assert response.json()["detail"] == "Order not found"


def test_create_eligible_refund_proposal(db_session: Session):
    response = create_test_proposal()

    assert response.status_code == 201

    data = response.json()

    assert data["proposal_id"] == "RP001"
    assert data["order_number"] == "4512"
    assert data["customer_id"] == "C101"
    assert data["amount"] == "1200.00"
    assert data["currency"] == "INR"
    assert data["rule_code"] == "RET-01"
    assert data["status"] == "pending"

    proposal = db_session.get(RefundProposalModel, "RP001")
    assert proposal is not None


def test_same_idempotency_key_returns_same_refund_proposal(
    db_session: Session,
):
    headers = get_headers()
    headers["Idempotency-Key"] = "refund-key-001"

    request_data = refund_request()

    first_response = client.post(
        "/refunds/proposals",
        headers=headers,
        json=request_data,
    )

    second_response = client.post(
        "/refunds/proposals",
        headers=headers,
        json=request_data,
    )

    assert first_response.status_code == 201
    assert second_response.status_code == 201

    assert first_response.json()["proposal_id"] == second_response.json()["proposal_id"]

    assert get_proposal_count(db_session) == 1


def test_same_idempotency_key_with_different_request_returns_conflict(
    db_session: Session,
):
    headers = get_headers()
    headers["Idempotency-Key"] = "refund-key-002"

    first_response = client.post(
        "/refunds/proposals",
        headers=headers,
        json=refund_request(),
    )

    second_request = refund_request()
    second_request["reason"] = "changed_mind"

    second_response = client.post(
        "/refunds/proposals",
        headers=headers,
        json=second_request,
    )

    assert first_response.status_code == 201
    assert second_response.status_code == 409
    assert get_proposal_count(db_session) == 1


def test_different_idempotency_keys_create_separate_refund_proposals(
    db_session: Session,
):
    first_headers = get_headers()
    first_headers["Idempotency-Key"] = "refund-key-003"

    second_headers = get_headers()
    second_headers["Idempotency-Key"] = "refund-key-004"

    first_response = client.post(
        "/refunds/proposals",
        headers=first_headers,
        json=refund_request(),
    )

    second_response = client.post(
        "/refunds/proposals",
        headers=second_headers,
        json=refund_request(),
    )

    assert first_response.status_code == 201
    assert second_response.status_code == 201

    assert first_response.json()["proposal_id"] != second_response.json()["proposal_id"]

    assert get_proposal_count(db_session) == 2


def test_refund_proposal_without_idempotency_key(db_session: Session):
    headers = get_headers()
    headers.pop("Idempotency-Key")

    response = client.post(
        "/refunds/proposals",
        headers=headers,
        json=refund_request(),
    )

    assert response.status_code == 422
    assert get_proposal_count(db_session) == 0


def test_ineligible_refund_proposal_not_created(db_session: Session):
    request_data = refund_request()
    request_data["request_date"] = "2027-01-05T10:00:00"

    response = client.post(
        "/refunds/proposals",
        headers=get_headers(),
        json=request_data,
    )

    assert response.status_code == 422
    assert db_session.get(RefundProposalModel, "RP001") is None
    assert get_proposal_count(db_session) == 0


def test_refund_proposal_missing_order(db_session: Session):
    response = client.post(
        "/refunds/proposals",
        headers=get_headers(),
        json=refund_request("9999"),
    )

    assert response.status_code == 404
    assert response.json()["detail"] == "Order not found"
    assert get_proposal_count(db_session) == 0


def test_approve_refund_proposal(db_session: Session):
    proposal_response = create_test_proposal()
    proposal_id = proposal_response.json()["proposal_id"]

    response = client.post(
        f"/refunds/proposals/{proposal_id}/decision",
        headers=get_headers("APPROVER101", "Approver@123"),
        json={"decision": "approved"},
    )

    assert response.status_code == 200

    data = response.json()

    assert data["proposal_id"] == proposal_id
    assert data["decision"] == "approved"
    assert data["amount"] == "1200.00"

    proposal = db_session.get(RefundProposalModel, proposal_id)
    assert proposal.status == "approved"


def test_reject_refund_proposal(db_session: Session):
    proposal_response = create_test_proposal()
    proposal_id = proposal_response.json()["proposal_id"]

    response = client.post(
        f"/refunds/proposals/{proposal_id}/decision",
        headers=get_headers("APPROVER101", "Approver@123"),
        json={"decision": "rejected"},
    )

    assert response.status_code == 200

    data = response.json()

    assert data["proposal_id"] == proposal_id
    assert data["decision"] == "rejected"

    proposal = db_session.get(RefundProposalModel, proposal_id)
    assert proposal.status == "rejected"


def test_already_decided_proposal_cannot_be_decided_again(
    db_session: Session,
):
    proposal_response = create_test_proposal()
    proposal_id = proposal_response.json()["proposal_id"]

    first_response = client.post(
        f"/refunds/proposals/{proposal_id}/decision",
        headers=get_headers("APPROVER101", "Approver@123"),
        json={"decision": "approved"},
    )

    assert first_response.status_code == 200

    second_response = client.post(
        f"/refunds/proposals/{proposal_id}/decision",
        headers=get_headers("ADMIN101", "Admin@123"),
        json={"decision": "rejected"},
    )

    assert second_response.status_code == 409
    assert "already has status: approved" in second_response.json()["detail"]

    proposal = db_session.get(RefundProposalModel, proposal_id)
    assert proposal.status == "approved"


def test_decide_missing_refund_proposal():
    response = client.post(
        "/refunds/proposals/RP999/decision",
        headers=get_headers("APPROVER101", "Approver@123"),
        json={"decision": "approved"},
    )

    assert response.status_code == 404
    assert response.json()["detail"] == "Refund proposal not found"


def test_invalid_refund_proposal_decision(db_session: Session):
    proposal_response = create_test_proposal()
    proposal_id = proposal_response.json()["proposal_id"]

    response = client.post(
        f"/refunds/proposals/{proposal_id}/decision",
        headers=get_headers("APPROVER101", "Approver@123"),
        json={"decision": "pending"},
    )

    assert response.status_code == 422

    proposal = db_session.get(RefundProposalModel, proposal_id)
    assert proposal.status == "pending"


def test_customer_cannot_check_refund():
    response = client.post(
        "/refunds/check",
        headers=get_headers("C101", "Customer@123"),
        json=refund_request(),
    )

    assert response.status_code == 403


def test_customer_cannot_create_refund_proposal():
    response = client.post(
        "/refunds/proposals",
        headers=get_headers("C101", "Customer@123"),
        json=refund_request(),
    )

    assert response.status_code == 403


def test_agent_cannot_approve_refund_proposal():
    proposal_response = create_test_proposal()
    proposal_id = proposal_response.json()["proposal_id"]

    response = client.post(
        f"/refunds/proposals/{proposal_id}/decision",
        headers=get_headers(),
        json={"decision": "approved"},
    )

    assert response.status_code == 403


def test_approver_cannot_create_refund_proposal():
    response = client.post(
        "/refunds/proposals",
        headers=get_headers("APPROVER101", "Approver@123"),
        json=refund_request(),
    )

    assert response.status_code == 403


def test_admin_can_create_refund_proposal():
    response = client.post(
        "/refunds/proposals",
        headers=get_headers("ADMIN101", "Admin@123"),
        json=refund_request(),
    )

    assert response.status_code == 201


def test_admin_can_approve_refund_proposal():
    proposal_response = create_test_proposal()
    proposal_id = proposal_response.json()["proposal_id"]

    response = client.post(
        f"/refunds/proposals/{proposal_id}/decision",
        headers=get_headers("ADMIN101", "Admin@123"),
        json={"decision": "approved"},
    )

    assert response.status_code == 200
    assert response.json()["decision"] == "approved"


def test_refund_check_without_token():
    response = client.post(
        "/refunds/check",
        json=refund_request(),
    )

    assert response.status_code == 401


def test_refund_proposal_without_token():
    response = client.post(
        "/refunds/proposals",
        json=refund_request(),
    )

    assert response.status_code == 401


def test_refund_decision_without_token():
    response = client.post(
        "/refunds/proposals/RP999/decision",
        json={"decision": "approved"},
    )

    assert response.status_code == 401
