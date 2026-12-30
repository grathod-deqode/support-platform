from datetime import date
from decimal import Decimal

from core.models import Order, Policy
from core.refund import calculate_refund


def create_order(amount=Decimal("10000.00")):
    return Order(
        order_number="4512",
        customer_id="C001",
        product_name="Laptop",
        quantity=1,
        total_amount=amount,
        order_status="delivered",
    )


def create_policy(
    valid_from=date(2026, 1, 1),
    valid_until=date(2026, 12, 31),
):
    return Policy(
        code="RET-01",
        version="1.0",
        valid_from=valid_from,
        valid_until=valid_until,
        category="general",
    )


def evaluate_refund(
    ticket_id,
    category,
    purchase_date,
    request_date,
    reason,
    amount=Decimal("10000.00"),
    policy=None,
):
    if policy is None:
        policy = create_policy()

    return calculate_refund(
        ticket_id=ticket_id,
        order=create_order(amount),
        product_category=category,
        purchase_date=purchase_date,
        request_date=request_date,
        policy=policy,
        reason=reason,
    )


def test_faulty_product_full_refund():
    result = evaluate_refund(
        "T001", "electronics", date(2026, 12, 1), date(2026, 12, 20), "faulty"
    )

    assert result.eligible is True
    assert result.amount == Decimal("10000.00")
    assert result.requires_manual_review is False


def test_electronics_within_10_days():
    result = evaluate_refund(
        "T002", "electronics", date(2026, 12, 1), date(2026, 12, 10), "changed_mind"
    )

    assert result.eligible is True
    assert result.amount == Decimal("9000.00")


def test_clothing_within_30_days():
    result = evaluate_refund(
        "T003", "clothing", date(2026, 12, 1), date(2026, 12, 30), "changed_mind"
    )

    assert result.eligible is True
    assert result.amount == Decimal("9000.00")


def test_electronics_return_window_expired():
    result = evaluate_refund(
        "T004", "electronics", date(2026, 12, 1), date(2026, 12, 12), "changed_mind"
    )

    assert result.eligible is False
    assert result.amount == Decimal("0.00")


def test_clothing_return_window_expired():
    result = evaluate_refund(
        "T005", "clothing", date(2026, 12, 1), date(2027, 1, 1), "changed_mind"
    )

    assert result.eligible is False
    assert result.amount == Decimal("0.00")


def test_unknown_category_requires_manual_review():
    result = evaluate_refund(
        "T006", "furniture", date(2026, 12, 1), date(2026, 12, 5), "changed_mind"
    )

    assert result.eligible is False
    assert result.requires_manual_review is True


def test_request_date_before_purchase_date():
    result = evaluate_refund(
        "T007", "electronics", date(2026, 12, 10), date(2026, 12, 5), "changed_mind"
    )

    assert result.eligible is False
    assert result.requires_manual_review is True


def test_unsupported_reason_requires_manual_review():
    result = evaluate_refund(
        "T008", "electronics", date(2026, 12, 1), date(2026, 12, 5), "other"
    )

    assert result.eligible is False
    assert result.requires_manual_review is True


def test_category_is_case_insensitive():
    result = evaluate_refund(
        "T009", "ELECTRONICS", date(2026, 12, 1), date(2026, 12, 5), "changed_mind"
    )

    assert result.eligible is True
    assert result.amount == Decimal("9000.00")


def test_electronics_last_allowed_day():
    result = evaluate_refund(
        "T010", "electronics", date(2026, 12, 1), date(2026, 12, 11), "changed_mind"
    )

    assert result.eligible is True


def test_electronics_day_after_return_window():
    result = evaluate_refund(
        "T011", "electronics", date(2026, 12, 1), date(2026, 12, 12), "changed_mind"
    )

    assert result.eligible is False


def test_clothing_last_allowed_day():
    result = evaluate_refund(
        "T012", "clothing", date(2026, 12, 1), date(2026, 12, 31), "changed_mind"
    )

    assert result.eligible is True


def test_clothing_day_after_return_window():
    result = evaluate_refund(
        "T013", "clothing", date(2026, 12, 1), date(2027, 1, 1), "changed_mind"
    )

    assert result.eligible is False


def test_refund_amount_has_two_decimal_places():
    result = evaluate_refund(
        "T014",
        "electronics",
        date(2026, 12, 1),
        date(2026, 12, 5),
        "changed_mind",
        amount=Decimal("999.99"),
    )

    assert result.amount == Decimal("899.99")
    assert result.amount.as_tuple().exponent == -2


def test_policy_valid_from_boundary():
    result = evaluate_refund(
        "T015", "electronics", date(2026, 1, 1), date(2026, 1, 1), "changed_mind"
    )

    assert result.eligible is True


def test_policy_valid_until_boundary():
    result = evaluate_refund(
        "T016", "electronics", date(2026, 12, 21), date(2026, 12, 31), "changed_mind"
    )

    assert result.eligible is True


def test_expired_policy_requires_manual_review():
    result = evaluate_refund(
        "T017", "electronics", date(2026, 12, 1), date(2027, 1, 1), "changed_mind"
    )

    assert result.eligible is False
    assert result.requires_manual_review is True
    assert "Policy is not valid" in result.reason


def test_future_policy_requires_manual_review():
    policy = create_policy(
        valid_from=date(2027, 1, 1),
        valid_until=date(2027, 12, 31),
    )

    result = evaluate_refund(
        "T018",
        "electronics",
        date(2026, 12, 1),
        date(2026, 12, 15),
        "changed_mind",
        policy=policy,
    )

    assert result.eligible is False
    assert result.requires_manual_review is True
