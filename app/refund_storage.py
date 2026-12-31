from decimal import Decimal
from uuid import uuid4

from sqlalchemy import select
from sqlalchemy.orm import Session

from core.models import Order, RefundProposal
from database.models import (
    AuditLogModel,
    IdCounterModel,
    IdempotencyRecordModel,
    OrderModel,
    RefundProposalModel,
)


def convert_order(order: OrderModel) -> Order:
    return Order(
        order_number=order.order_number,
        customer_id=order.customer_id,
        product_name=order.product_name,
        quantity=order.quantity,
        total_amount=Decimal(order.total_amount),
        order_status=order.order_status,
    )


def convert_proposal(proposal: RefundProposalModel) -> RefundProposal:
    return RefundProposal(
        proposal_id=proposal.proposal_id,
        order_number=proposal.order_number,
        customer_id=proposal.customer_id,
        amount=Decimal(proposal.amount),
        reason=proposal.reason,
        rule_code=proposal.rule_code,
        status=proposal.status,
        created_at=proposal.created_at,
    )


def get_order(db: Session, order_number: str) -> Order | None:
    order = db.get(OrderModel, order_number)

    if order is None:
        return None

    return convert_order(order)


def add_audit_log(
    db: Session,
    user_id: str,
    action: str,
    resource: str,
    resource_id: str,
) -> None:
    audit_id = f"AUD{uuid4().hex[:12].upper()}"

    audit_log = AuditLogModel(
        audit_id=audit_id,
        user_id=user_id,
        action=action,
        resource=resource,
        resource_id=resource_id,
    )

    db.add(audit_log)


def create_refund_proposal_idempotent(
    db: Session,
    order: Order,
    amount: Decimal,
    reason: str,
    rule_code: str,
    user_id: str,
    idempotency_key: str,
    request_data: tuple[str, ...],
) -> tuple[RefundProposal | None, bool]:
    try:
        counter = db.execute(
            select(IdCounterModel)
            .where(IdCounterModel.name == "refund_proposal")
            .with_for_update()
        ).scalar_one()

        existing_record = db.execute(
            select(IdempotencyRecordModel).where(
                IdempotencyRecordModel.user_id == user_id,
                IdempotencyRecordModel.operation == "create_refund_proposal",
                IdempotencyRecordModel.idempotency_key == idempotency_key,
            )
        ).scalar_one_or_none()

        if existing_record is not None:
            if existing_record.request_data != list(request_data):
                db.rollback()
                return None, False

            proposal = db.get(
                RefundProposalModel,
                existing_record.resource_id,
            )

            if proposal is None:
                db.rollback()
                return None, False

            result = convert_proposal(proposal)
            db.rollback()

            return result, False

        counter.value += 1
        proposal_id = f"RP{counter.value:03d}"

        proposal_model = RefundProposalModel(
            proposal_id=proposal_id,
            order_number=order.order_number,
            customer_id=order.customer_id,
            amount=amount,
            reason=reason,
            rule_code=rule_code,
            status="pending",
        )

        idempotency_record = IdempotencyRecordModel(
            user_id=user_id,
            operation="create_refund_proposal",
            idempotency_key=idempotency_key,
            request_data=list(request_data),
            resource_id=proposal_id,
        )

        db.add(proposal_model)
        db.add(idempotency_record)

        add_audit_log(
            db=db,
            user_id=user_id,
            action="refund_proposal_created",
            resource="refund_proposal",
            resource_id=proposal_id,
        )

        db.commit()
        db.refresh(proposal_model)

        return convert_proposal(proposal_model), True

    except Exception:
        db.rollback()
        raise


def decide_refund_proposal(
    db: Session,
    proposal_id: str,
    decision: str,
    user_id: str,
) -> tuple[RefundProposal | None, bool]:
    try:
        proposal = db.execute(
            select(RefundProposalModel)
            .where(RefundProposalModel.proposal_id == proposal_id)
            .with_for_update()
        ).scalar_one_or_none()

        if proposal is None:
            db.rollback()
            return None, False

        if proposal.status != "pending":
            result = convert_proposal(proposal)
            db.rollback()
            return result, False

        proposal.status = decision

        add_audit_log(
            db=db,
            user_id=user_id,
            action=f"refund_proposal_{decision}",
            resource="refund_proposal",
            resource_id=proposal.proposal_id,
        )

        db.commit()
        db.refresh(proposal)

        return convert_proposal(proposal), True

    except Exception:
        db.rollback()
        raise
