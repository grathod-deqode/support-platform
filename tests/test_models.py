from datetime import date, datetime
from decimal import Decimal

from core.models import Order, Policy, RefundDecision, Ticket


def test_ticket_model():
    ticket = Ticket(
        ticket_id="T001",
        customer_id="C001",
        order_number="4512",
        message="My order is delayed",
        category="delivery",
        created_at=datetime(2026, 12, 30, 10, 0),
    )

    assert ticket.ticket_id == "T001"
    assert ticket.customer_id == "C001"
    assert ticket.order_number == "4512"


def test_order_model():
    order = Order(
        order_number="4512",
        customer_id="C001",
        product_name="Laptop",
        quantity=1,
        total_amount=Decimal("50000.00"),
        order_status="delivered",
    )

    assert order.order_number == "4512"
    assert order.quantity == 1
    assert order.total_amount == Decimal("50000.00")


def test_policy_model():
    policy = Policy(
        code="RET-01",
        version="1.0",
        valid_from=date(2026, 1, 1),
        valid_until=date(2026, 12, 31),
        category="general",
    )

    assert policy.code == "RET-01"
    assert policy.version == "1.0"
    assert policy.category == "general"


def test_refund_decision_model():
    decision = RefundDecision(
        ticket_id="T001",
        eligible=True,
        amount=Decimal("1500.00"),
        reason="Damaged product",
        requires_manual_review=False,
    )

    assert decision.ticket_id == "T001"
    assert decision.eligible is True
    assert decision.amount == Decimal("1500.00")
    assert decision.requires_manual_review is False
