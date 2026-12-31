from datetime import datetime
from decimal import Decimal

import pytest
from pydantic import ValidationError

from app.schemas import (
    OrderResponse,
    RefundCheckRequest,
    TicketCreateRequest,
    TicketResponse,
    TicketUpdateRequest,
)


def test_ticket_create_valid_data():
    ticket = TicketCreateRequest(
        order_number="4512",
        message="My order is damaged",
        category="refund",
    )

    assert ticket.order_number == "4512"
    assert ticket.category == "refund"
    assert "customer_id" not in ticket.model_dump()


def test_ticket_create_ignores_customer_id_from_request():
    ticket = TicketCreateRequest(
        customer_id="C999",
        order_number="4512",
        message="My order is damaged",
        category="refund",
    )

    assert ticket.order_number == "4512"
    assert "customer_id" not in ticket.model_dump()


def test_ticket_create_rejects_empty_message():
    with pytest.raises(ValidationError):
        TicketCreateRequest(
            order_number="4512",
            message="",
            category="refund",
        )


def test_ticket_create_does_not_require_customer_id():
    ticket = TicketCreateRequest(
        order_number="4512",
        message="My order is damaged",
        category="refund",
    )

    assert ticket.order_number == "4512"


def test_ticket_create_rejects_long_message():
    with pytest.raises(ValidationError):
        TicketCreateRequest(
            order_number="4512",
            message="A" * 5001,
            category="refund",
        )


def test_ticket_update_allows_optional_fields():
    update = TicketUpdateRequest(status="resolved")

    assert update.status == "resolved"
    assert update.owner_id is None


def test_ticket_response_valid_data():
    ticket = TicketResponse(
        ticket_id="T101",
        customer_id="C101",
        order_number="4512",
        message="My order is damaged",
        category="refund",
        status="open",
        created_at=datetime(2026, 12, 30, 10, 0, 0),
    )

    assert ticket.ticket_id == "T101"
    assert ticket.status == "open"


def test_order_response_valid_data():
    order = OrderResponse(
        order_number="4512",
        customer_id="C101",
        product_name="Laptop",
        quantity=1,
        total_amount=Decimal("1200.00"),
        order_status="delivered",
    )

    assert order.total_amount == Decimal("1200.00")
    assert order.quantity == 1


def test_refund_check_request_valid_data():
    request = RefundCheckRequest(
        order_number="4512",
        product_category="electronics",
        purchase_date=datetime(2026, 12, 20),
        request_date=datetime(2026, 12, 30),
        reason="faulty",
    )

    assert request.order_number == "4512"
    assert request.reason == "faulty"
