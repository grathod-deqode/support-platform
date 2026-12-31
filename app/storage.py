from datetime import datetime, timezone
from decimal import Decimal
from threading import Lock, RLock

from core.models import Order, RefundProposal, Ticket, TicketEscalation


tickets: dict[str, Ticket] = {}
ticket_status: dict[str, str] = {}
ticket_owners: dict[str, str | None] = {}

orders: dict[str, Order] = {
    "4512": Order(
        order_number="4512",
        customer_id="C101",
        product_name="Wireless Headphones",
        quantity=1,
        total_amount=Decimal("1200.00"),
        order_status="delivered",
    )
}

refund_proposals: dict[str, RefundProposal] = {}
draft_jobs: dict[str, dict] = {}
draft_feedback: dict[str, dict] = {}
ticket_escalations: dict[str, TicketEscalation] = {}
audit_logs: list[dict] = []

idempotency_records: dict[
    tuple[str, str],
    tuple[tuple[str, str, str], Ticket],
] = {}

refund_idempotency_records: dict[
    tuple[str, str],
    tuple[tuple[str, ...], RefundProposal],
] = {}

draft_idempotency_records: dict[
    tuple[str, str],
    tuple[tuple[str, ...], dict],
] = {}

escalation_idempotency_records: dict[
    tuple[str, str],
    tuple[tuple[str, str, str, str], TicketEscalation],
] = {}

feedback_idempotency_records: dict[
    tuple[str, str],
    tuple[tuple[str, str, str, str], dict],
] = {}

next_ticket_number = 1
next_proposal_number = 1
next_draft_job_number = 1
next_feedback_number = 1
next_audit_number = 1

ticket_creation_lock = Lock()
refund_proposal_lock = Lock()
draft_job_lock = Lock()
draft_feedback_lock = RLock()
escalation_lock = Lock()
audit_log_lock = Lock()


def create_ticket(
    customer_id: str,
    order_number: str,
    message: str,
    category: str,
) -> Ticket:
    global next_ticket_number

    ticket_id = f"T{next_ticket_number:03d}"
    next_ticket_number += 1

    ticket = Ticket(
        ticket_id=ticket_id,
        customer_id=customer_id,
        order_number=order_number,
        message=message,
        category=category.lower(),
        created_at=datetime.now(timezone.utc),
    )

    tickets[ticket_id] = ticket
    ticket_status[ticket_id] = "open"
    ticket_owners[ticket_id] = None

    return ticket


def create_ticket_idempotent(
    customer_id: str,
    order_number: str,
    message: str,
    category: str,
    idempotency_key: str,
) -> tuple[Ticket | None, bool]:
    request_data = (order_number, message, category.lower())
    record_key = (customer_id, idempotency_key)

    with ticket_creation_lock:
        existing_record = idempotency_records.get(record_key)

        if existing_record is not None:
            existing_request, existing_ticket = existing_record

            if existing_request != request_data:
                return None, False

            return existing_ticket, False

        ticket = create_ticket(
            customer_id=customer_id,
            order_number=order_number,
            message=message,
            category=category,
        )

        idempotency_records[record_key] = (request_data, ticket)

        return ticket, True


def get_ticket(ticket_id: str) -> Ticket | None:
    return tickets.get(ticket_id)


def list_tickets() -> list[Ticket]:
    return list(tickets.values())


def get_order(order_number: str) -> Order | None:
    return orders.get(order_number)


def create_refund_proposal(
    order: Order,
    amount: Decimal,
    reason: str,
    rule_code: str,
) -> RefundProposal:
    global next_proposal_number

    proposal_id = f"RP{next_proposal_number:03d}"
    next_proposal_number += 1

    proposal = RefundProposal(
        proposal_id=proposal_id,
        order_number=order.order_number,
        customer_id=order.customer_id,
        amount=amount,
        reason=reason,
        rule_code=rule_code,
        status="pending",
        created_at=datetime.now(timezone.utc),
    )

    refund_proposals[proposal_id] = proposal

    return proposal


def create_refund_proposal_idempotent(
    order: Order,
    amount: Decimal,
    reason: str,
    rule_code: str,
    user_id: str,
    idempotency_key: str,
    request_data: tuple[str, ...],
) -> tuple[RefundProposal | None, bool]:
    record_key = (user_id, idempotency_key)

    with refund_proposal_lock:
        existing_record = refund_idempotency_records.get(record_key)

        if existing_record is not None:
            existing_request, existing_proposal = existing_record

            if existing_request != request_data:
                return None, False

            return existing_proposal, False

        proposal = create_refund_proposal(
            order=order,
            amount=amount,
            reason=reason,
            rule_code=rule_code,
        )

        refund_idempotency_records[record_key] = (
            request_data,
            proposal,
        )

        return proposal, True


def get_refund_proposal(proposal_id: str) -> RefundProposal | None:
    return refund_proposals.get(proposal_id)


def decide_refund_proposal(
    proposal_id: str,
    decision: str,
) -> tuple[RefundProposal | None, bool]:
    with refund_proposal_lock:
        proposal = refund_proposals.get(proposal_id)

        if proposal is None:
            return None, False

        if proposal.status != "pending":
            return proposal, False

        proposal.status = decision

        return proposal, True


def create_draft_job(ticket_id: str) -> dict:
    global next_draft_job_number

    job_id = f"DJ{next_draft_job_number:03d}"
    next_draft_job_number += 1

    job = {
        "job_id": job_id,
        "ticket_id": ticket_id,
        "status": "queued",
        "draft": None,
        "error": None,
        "created_at": datetime.now(timezone.utc),
    }

    draft_jobs[job_id] = job

    return job


def create_draft_job_idempotent(
    ticket_id: str,
    user_id: str,
    idempotency_key: str,
) -> tuple[dict | None, bool]:
    request_data = (ticket_id,)
    record_key = (user_id, idempotency_key)

    with draft_job_lock:
        existing_record = draft_idempotency_records.get(record_key)

        if existing_record is not None:
            existing_request, existing_job = existing_record

            if existing_request != request_data:
                return None, False

            return existing_job, False

        job = create_draft_job(ticket_id)

        draft_idempotency_records[record_key] = (
            request_data,
            job,
        )

        return job, True


def get_draft_job(job_id: str) -> dict | None:
    return draft_jobs.get(job_id)


def update_draft_job(
    job_id: str,
    status: str,
    draft: str | None = None,
    error: str | None = None,
) -> dict | None:
    job = draft_jobs.get(job_id)

    if job is None:
        return None

    job["status"] = status
    job["draft"] = draft
    job["error"] = error

    return job


def create_draft_feedback(
    job_id: str,
    ticket_id: str,
    status: str,
    edited_draft: str | None = None,
    comments: str | None = None,
) -> tuple[dict | None, bool]:
    global next_feedback_number

    with draft_feedback_lock:
        if job_id in draft_feedback:
            return draft_feedback[job_id], False

        feedback_id = f"DF{next_feedback_number:03d}"
        next_feedback_number += 1

        feedback = {
            "feedback_id": feedback_id,
            "job_id": job_id,
            "ticket_id": ticket_id,
            "status": status,
            "edited_draft": edited_draft,
            "comments": comments,
            "created_at": datetime.now(timezone.utc),
        }

        draft_feedback[job_id] = feedback

        return feedback, True


def create_draft_feedback_idempotent(
    job_id: str,
    ticket_id: str,
    status: str,
    edited_draft: str | None,
    comments: str | None,
    user_id: str,
    idempotency_key: str,
) -> tuple[dict | None, str]:
    request_data = (
        job_id,
        status,
        edited_draft or "",
        comments or "",
    )

    record_key = (user_id, idempotency_key)

    with draft_feedback_lock:
        existing_record = feedback_idempotency_records.get(record_key)

        if existing_record is not None:
            existing_request, existing_feedback = existing_record

            if existing_request != request_data:
                return None, "key_conflict"

            return existing_feedback, "replayed"

        if job_id in draft_feedback:
            return None, "already_submitted"

        feedback, created = create_draft_feedback(
            job_id=job_id,
            ticket_id=ticket_id,
            status=status,
            edited_draft=edited_draft,
            comments=comments,
        )

        if not created:
            return None, "already_submitted"

        feedback_idempotency_records[record_key] = (
            request_data,
            feedback,
        )

        return feedback, "created"


def get_draft_feedback(job_id: str) -> dict | None:
    return draft_feedback.get(job_id)


def create_ticket_escalation(
    ticket_id: str,
    assigned_to: str | None,
    team: str,
    reason: str,
) -> TicketEscalation:
    escalation = TicketEscalation(
        ticket_id=ticket_id,
        assigned_to=assigned_to,
        team=team,
        reason=reason,
        status="escalated",
        created_at=datetime.now(timezone.utc),
    )

    ticket_escalations[ticket_id] = escalation
    ticket_status[ticket_id] = "escalated"
    ticket_owners[ticket_id] = assigned_to

    return escalation


def create_ticket_escalation_idempotent(
    ticket_id: str,
    assigned_to: str | None,
    team: str,
    reason: str,
    user_id: str,
    idempotency_key: str,
) -> tuple[TicketEscalation | None, str]:
    request_data = (
        ticket_id,
        assigned_to or "",
        team,
        reason,
    )
    record_key = (user_id, idempotency_key)

    with escalation_lock:
        existing_record = escalation_idempotency_records.get(record_key)

        if existing_record is not None:
            existing_request, existing_escalation = existing_record

            if existing_request != request_data:
                return None, "key_conflict"

            return existing_escalation, "replayed"

        if ticket_id in ticket_escalations:
            return None, "already_escalated"

        escalation = create_ticket_escalation(
            ticket_id=ticket_id,
            assigned_to=assigned_to,
            team=team,
            reason=reason,
        )

        escalation_idempotency_records[record_key] = (
            request_data,
            escalation,
        )

        return escalation, "created"


def get_ticket_escalation(
    ticket_id: str,
) -> TicketEscalation | None:
    return ticket_escalations.get(ticket_id)


def list_ticket_escalations() -> list[TicketEscalation]:
    return list(ticket_escalations.values())


def create_audit_log(
    user_id: str,
    action: str,
    resource: str,
    resource_id: str,
) -> dict:
    global next_audit_number

    with audit_log_lock:
        audit_log = {
            "audit_id": f"AUD{next_audit_number:03d}",
            "user_id": user_id,
            "action": action,
            "resource": resource,
            "resource_id": resource_id,
            "timestamp": datetime.now(timezone.utc),
        }

        next_audit_number += 1
        audit_logs.append(audit_log)

        return audit_log


def list_audit_logs() -> list[dict]:
    with audit_log_lock:
        return list(audit_logs)
