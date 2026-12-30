from datetime import datetime, timedelta

from core.models import Ticket
from core.repeat_detector import detect_repeat_ticket


def create_ticket(
    customer_id,
    message,
    created_at,
    order_number="4512",
):
    return Ticket(
        ticket_id="T001",
        customer_id=customer_id,
        order_number=order_number,
        message=message,
        category="delivery",
        created_at=created_at,
    )


def test_exact_duplicate_message():
    current_time = datetime(2026, 12, 30, 12, 0)

    existing_tickets = [
        create_ticket(
            "C001",
            "My order is delayed",
            current_time - timedelta(hours=2),
        )
    ]

    result = detect_repeat_ticket(
        "C001",
        "4512",
        "My order is delayed",
        existing_tickets,
        current_time,
    )

    assert result["is_repeat"] is True
    assert "Exact duplicate" in result["reason"]


def test_similar_message():
    current_time = datetime(2026, 12, 30, 12, 0)

    existing_tickets = [
        create_ticket(
            "C001",
            "My order is delayed",
            current_time - timedelta(hours=2),
        )
    ]

    result = detect_repeat_ticket(
        "C001",
        "4512",
        "My order is very delayed",
        existing_tickets,
        current_time,
    )

    assert result["is_repeat"] is True
    assert "Similar message" in result["reason"]


def test_different_customer_not_repeat():
    current_time = datetime(2026, 12, 30, 12, 0)

    existing_tickets = [
        create_ticket(
            "C002",
            "My order is delayed",
            current_time - timedelta(hours=2),
        )
    ]

    result = detect_repeat_ticket(
        "C001",
        "4512",
        "My order is delayed",
        existing_tickets,
        current_time,
    )

    assert result["is_repeat"] is False


def test_different_order_not_repeat():
    current_time = datetime(2026, 12, 30, 12, 0)

    existing_tickets = [
        create_ticket(
            "C001",
            "My order is delayed",
            current_time - timedelta(hours=2),
            order_number="9999",
        )
    ]

    result = detect_repeat_ticket(
        "C001",
        "4512",
        "My order is delayed",
        existing_tickets,
        current_time,
    )

    assert result["is_repeat"] is False


def test_ticket_older_than_48_hours_not_repeat():
    current_time = datetime(2026, 12, 30, 12, 0)

    existing_tickets = [
        create_ticket(
            "C001",
            "My order is delayed",
            current_time - timedelta(hours=49),
        )
    ]

    result = detect_repeat_ticket(
        "C001",
        "4512",
        "My order is delayed",
        existing_tickets,
        current_time,
    )

    assert result["is_repeat"] is False


def test_no_existing_tickets():
    current_time = datetime(2026, 12, 30, 12, 0)

    result = detect_repeat_ticket(
        "C001",
        "4512",
        "My order is delayed",
        [],
        current_time,
    )

    assert result["is_repeat"] is False
    assert "No repeat ticket" in result["reason"]


def test_ticket_exactly_48_hours_old_is_repeat():
    current_time = datetime(2026, 12, 30, 12, 0)

    existing_tickets = [
        create_ticket(
            "C001",
            "My order is delayed",
            current_time - timedelta(hours=48),
        )
    ]

    result = detect_repeat_ticket(
        "C001",
        "4512",
        "My order is delayed",
        existing_tickets,
        current_time,
    )

    assert result["is_repeat"] is True


def test_future_ticket_is_not_repeat():
    current_time = datetime(2026, 12, 30, 12, 0)

    existing_tickets = [
        create_ticket(
            "C001",
            "My order is delayed",
            current_time + timedelta(hours=1),
        )
    ]

    result = detect_repeat_ticket(
        "C001",
        "4512",
        "My order is delayed",
        existing_tickets,
        current_time,
    )

    assert result["is_repeat"] is False


def test_message_with_different_case_and_punctuation_is_duplicate():
    current_time = datetime(2026, 12, 30, 12, 0)

    existing_tickets = [
        create_ticket(
            "C001",
            "My order is delayed!",
            current_time - timedelta(hours=2),
        )
    ]

    result = detect_repeat_ticket(
        "C001",
        "4512",
        "MY ORDER IS DELAYED",
        existing_tickets,
        current_time,
    )

    assert result["is_repeat"] is True
    assert "Exact duplicate" in result["reason"]
