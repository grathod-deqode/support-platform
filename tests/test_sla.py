from datetime import datetime, timedelta

from core.sla import calculate_sla


def test_safety_ticket_sla():
    created_at = datetime(2026, 12, 30, 10, 0)

    result = calculate_sla("safety", created_at)

    assert result["priority"] == "critical"
    assert result["response_deadline"] == created_at + timedelta(hours=1)


def test_delivery_ticket_sla():
    created_at = datetime(2026, 12, 30, 10, 0)

    result = calculate_sla("delivery", created_at)

    assert result["priority"] == "medium"
    assert result["response_deadline"] == created_at + timedelta(hours=24)


def test_payment_ticket_sla():
    created_at = datetime(2026, 12, 30, 10, 0)

    result = calculate_sla("payment", created_at)

    assert result["priority"] == "high"
    assert result["response_deadline"] == created_at + timedelta(hours=4)


def test_unknown_category_sla():
    created_at = datetime(2026, 12, 30, 10, 0)

    result = calculate_sla("other", created_at)

    assert result["priority"] == "normal"
    assert result["response_deadline"] == created_at + timedelta(hours=48)
    assert "Default SLA" in result["reason"]


def test_category_case_insensitive():
    created_at = datetime(2026, 12, 30, 10, 0)

    result = calculate_sla("SAFETY", created_at)

    assert result["priority"] == "critical"
