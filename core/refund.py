from datetime import date
from decimal import ROUND_HALF_UP, Decimal

from core.models import Order, Policy, RefundDecision

RETURN_WINDOWS = {
    "electronics": 10,
    "clothing": 30,
}


def calculate_refund(
    ticket_id: str,
    order: Order,
    product_category: str,
    purchase_date: date,
    request_date: date,
    policy: Policy,
    reason: str,
) -> RefundDecision:
    product_category = product_category.lower()
    reason = reason.lower()

    if request_date < purchase_date:
        return RefundDecision(
            ticket_id=ticket_id,
            eligible=False,
            amount=Decimal("0.00"),
            reason="Invalid request date",
            requires_manual_review=True,
        )

    # Check policy validity using request date
    if not policy.valid_from <= request_date <= policy.valid_until:
        return RefundDecision(
            ticket_id=ticket_id,
            eligible=False,
            amount=Decimal("0.00"),
            reason="Policy is not valid on request date: manual review required",
            requires_manual_review=True,
        )

    if reason == "faulty":
        refund_amount = order.total_amount.quantize(
            Decimal("0.01"),
            rounding=ROUND_HALF_UP,
        )

        return RefundDecision(
            ticket_id=ticket_id,
            eligible=True,
            amount=refund_amount,
            reason="Faulty product: full refund allowed",
            requires_manual_review=False,
        )

    return_window = RETURN_WINDOWS.get(product_category)

    if return_window is None:
        return RefundDecision(
            ticket_id=ticket_id,
            eligible=False,
            amount=Decimal("0.00"),
            reason="Unknown category: manual review required",
            requires_manual_review=True,
        )

    days_since_purchase = (request_date - purchase_date).days

    if days_since_purchase > return_window:
        return RefundDecision(
            ticket_id=ticket_id,
            eligible=False,
            amount=Decimal("0.00"),
            reason="Return window expired",
            requires_manual_review=False,
        )

    if reason == "changed_mind":
        fee = (order.total_amount * Decimal("0.10")).quantize(
            Decimal("0.01"),
            rounding=ROUND_HALF_UP,
        )

        refund_amount = (order.total_amount - fee).quantize(
            Decimal("0.01"),
            rounding=ROUND_HALF_UP,
        )

        return RefundDecision(
            ticket_id=ticket_id,
            eligible=True,
            amount=refund_amount,
            reason="Changed mind: 10% cancellation fee applied",
            requires_manual_review=False,
        )

    return RefundDecision(
        ticket_id=ticket_id,
        eligible=False,
        amount=Decimal("0.00"),
        reason="Unsupported refund reason: manual review required",
        requires_manual_review=True,
    )
