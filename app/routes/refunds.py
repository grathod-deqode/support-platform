import json
from datetime import date
from pathlib import Path

from fastapi import APIRouter, Depends, Header, HTTPException

from app.dependencies import require_roles
from app.schemas import (
    RefundCheckRequest,
    RefundCheckResponse,
    RefundProposalCreateRequest,
    RefundProposalDecisionRequest,
    RefundProposalDecisionResponse,
    RefundProposalResponse,
)
from app.storage import (
    create_audit_log,
    create_refund_proposal_idempotent,
    decide_refund_proposal,
    get_order,
)
from core.models import Policy
from core.refund import calculate_refund


router = APIRouter(prefix="/refunds", tags=["Refunds"])

POLICY_FILE = (
    Path(__file__).resolve().parents[2] / "data" / "policies" / "refund_policy.json"
)


def load_refund_policy() -> Policy:
    with POLICY_FILE.open(encoding="utf-8") as file:
        policy_data = json.load(file)

    return Policy(
        code=policy_data["code"],
        version=policy_data["version"],
        valid_from=date.fromisoformat(policy_data["valid_from"]),
        valid_until=date.fromisoformat(policy_data["valid_until"]),
        category=policy_data["category"],
    )


def calculate_refund_decision(request, order):
    policy = load_refund_policy()

    return calculate_refund(
        ticket_id=f"CHECK-{order.order_number}",
        order=order,
        product_category=request.product_category,
        purchase_date=request.purchase_date.date(),
        request_date=request.request_date.date(),
        policy=policy,
        reason=request.reason,
    )


@router.post("/check", response_model=RefundCheckResponse)
def check_refund_eligibility(
    request: RefundCheckRequest,
    current_user: dict = Depends(require_roles("agent", "admin")),
):
    order = get_order(request.order_number)

    if order is None:
        raise HTTPException(
            status_code=404,
            detail="Order not found",
        )

    decision = calculate_refund_decision(request, order)

    return RefundCheckResponse(
        eligible=decision.eligible,
        amount=str(decision.amount),
        currency="INR",
        reason=decision.reason,
        requires_manual_review=decision.requires_manual_review,
    )


@router.post("/proposals", response_model=RefundProposalResponse, status_code=201)
def create_new_refund_proposal(
    request: RefundProposalCreateRequest,
    current_user: dict = Depends(require_roles("agent", "admin")),
    idempotency_key: str = Header(
        min_length=1,
        max_length=100,
        alias="Idempotency-Key",
    ),
):
    order = get_order(request.order_number)

    if order is None:
        raise HTTPException(
            status_code=404,
            detail="Order not found",
        )

    decision = calculate_refund_decision(request, order)

    if not decision.eligible:
        raise HTTPException(
            status_code=422,
            detail=decision.reason,
        )

    if decision.requires_manual_review:
        raise HTTPException(
            status_code=422,
            detail="Manual review is required before creating a proposal",
        )

    policy = load_refund_policy()

    request_data = (
        request.order_number,
        request.product_category.lower(),
        request.purchase_date.isoformat(),
        request.request_date.isoformat(),
        request.reason.lower(),
    )

    proposal, created = create_refund_proposal_idempotent(
        order=order,
        amount=decision.amount,
        reason=decision.reason,
        rule_code=policy.code,
        user_id=current_user["user_id"],
        idempotency_key=idempotency_key,
        request_data=request_data,
    )

    if proposal is None:
        raise HTTPException(
            status_code=409,
            detail="Idempotency key was already used with a different request",
        )

    if created:
        create_audit_log(
            user_id=current_user["user_id"],
            action="refund_proposal_created",
            resource="refund_proposal",
            resource_id=proposal.proposal_id,
        )

    return RefundProposalResponse(
        proposal_id=proposal.proposal_id,
        order_number=proposal.order_number,
        customer_id=proposal.customer_id,
        amount=str(proposal.amount),
        currency="INR",
        reason=proposal.reason,
        rule_code=proposal.rule_code,
        status=proposal.status,
        created_at=proposal.created_at,
    )


@router.post(
    "/proposals/{proposal_id}/decision",
    response_model=RefundProposalDecisionResponse,
)
def decide_refund_proposal_endpoint(
    proposal_id: str,
    request: RefundProposalDecisionRequest,
    current_user: dict = Depends(require_roles("approver", "admin")),
):
    proposal, updated = decide_refund_proposal(
        proposal_id=proposal_id,
        decision=request.decision,
    )

    if proposal is None:
        raise HTTPException(
            status_code=404,
            detail="Refund proposal not found",
        )

    if not updated:
        raise HTTPException(
            status_code=409,
            detail=f"Refund proposal already has status: {proposal.status}",
        )

    create_audit_log(
        user_id=current_user["user_id"],
        action=f"refund_proposal_{proposal.status}",
        resource="refund_proposal",
        resource_id=proposal.proposal_id,
    )

    return RefundProposalDecisionResponse(
        proposal_id=proposal.proposal_id,
        order_number=proposal.order_number,
        customer_id=proposal.customer_id,
        amount=str(proposal.amount),
        currency="INR",
        decision=proposal.status,
        reason=proposal.reason,
        rule_code=proposal.rule_code,
        created_at=proposal.created_at,
    )
