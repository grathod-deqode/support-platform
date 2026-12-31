from fastapi import APIRouter, BackgroundTasks, Depends, Header, HTTPException, Query

from app.dependencies import get_current_user, require_roles
from app.schemas import (
    DraftFeedbackRequest,
    DraftFeedbackResponse,
    DraftJobCreateResponse,
    DraftJobStatusResponse,
    TicketCreateRequest,
    TicketEscalationRequest,
    TicketEscalationResponse,
    TicketListResponse,
    TicketResponse,
    TicketUpdateRequest,
)
from app.storage import (
    create_audit_log,
    create_draft_feedback_idempotent,
    create_draft_job_idempotent,
    create_ticket_escalation_idempotent,
    create_ticket_idempotent,
    get_draft_job,
    get_order,
    get_ticket,
    list_tickets,
    ticket_owners,
    ticket_status,
    update_draft_job,
)


router = APIRouter(prefix="/tickets", tags=["Tickets"])
drafts_router = APIRouter(prefix="/drafts", tags=["Drafts"])


def build_ticket_response(ticket) -> TicketResponse:
    return TicketResponse(
        ticket_id=ticket.ticket_id,
        customer_id=ticket.customer_id,
        order_number=ticket.order_number,
        message=ticket.message,
        category=ticket.category,
        status=ticket_status[ticket.ticket_id],
        owner_id=ticket_owners[ticket.ticket_id],
        created_at=ticket.created_at,
    )


def check_ticket_access(ticket, current_user: dict):
    if current_user["role"] == "customer":
        if ticket.customer_id != current_user["user_id"]:
            raise HTTPException(
                status_code=404,
                detail="Ticket not found",
            )


def process_draft_job(job_id: str):
    job = get_draft_job(job_id)

    if job is None:
        return

    try:
        update_draft_job(
            job_id=job_id,
            status="processing",
        )

        ticket = get_ticket(job["ticket_id"])

        if ticket is None:
            raise ValueError("Ticket not found")

        draft = (
            f"Dear Customer,\n\n"
            f"Thank you for contacting our support team regarding "
            f"your {ticket.category} issue.\n\n"
            f"We understand your concern: {ticket.message}\n\n"
            f"Our support team is reviewing your request. "
            f"We will provide an update as soon as possible.\n\n"
            f"Regards,\nCustomer Support Team"
        )

        update_draft_job(
            job_id=job_id,
            status="completed",
            draft=draft,
        )

    except Exception as error:
        update_draft_job(
            job_id=job_id,
            status="failed",
            error=str(error),
        )


@router.post("", response_model=TicketResponse, status_code=201)
def create_new_ticket(
    request: TicketCreateRequest,
    current_user: dict = Depends(require_roles("customer")),
    idempotency_key: str = Header(
        min_length=1,
        max_length=100,
        alias="Idempotency-Key",
    ),
):
    order = get_order(request.order_number)

    if order is None or order.customer_id != current_user["user_id"]:
        raise HTTPException(
            status_code=404,
            detail="Order not found",
        )

    ticket, created = create_ticket_idempotent(
        customer_id=current_user["user_id"],
        order_number=request.order_number,
        message=request.message,
        category=request.category,
        idempotency_key=idempotency_key,
    )

    if ticket is None:
        raise HTTPException(
            status_code=409,
            detail="Idempotency key was already used with a different request",
        )

    if created:
        create_audit_log(
            user_id=current_user["user_id"],
            action="ticket_created",
            resource="ticket",
            resource_id=ticket.ticket_id,
        )

    return build_ticket_response(ticket)


@router.get("", response_model=TicketListResponse)
def get_all_tickets(
    status: str | None = Query(default=None),
    customer_id: str | None = Query(default=None),
    current_user: dict = Depends(require_roles("agent", "admin")),
):
    filtered_tickets = list_tickets()

    if status:
        filtered_tickets = [
            ticket
            for ticket in filtered_tickets
            if ticket_status[ticket.ticket_id] == status
        ]

    if customer_id:
        filtered_tickets = [
            ticket for ticket in filtered_tickets if ticket.customer_id == customer_id
        ]

    return TicketListResponse(
        total=len(filtered_tickets),
        tickets=[build_ticket_response(ticket) for ticket in filtered_tickets],
    )


@router.get("/{ticket_id}", response_model=TicketResponse)
def get_ticket_details(
    ticket_id: str,
    current_user: dict = Depends(get_current_user),
):
    ticket = get_ticket(ticket_id)

    if ticket is None:
        raise HTTPException(
            status_code=404,
            detail="Ticket not found",
        )

    check_ticket_access(ticket, current_user)

    if current_user["role"] not in {"customer", "agent", "admin"}:
        raise HTTPException(
            status_code=403,
            detail="You do not have permission to access this resource",
        )

    return build_ticket_response(ticket)


@router.patch("/{ticket_id}", response_model=TicketResponse)
def update_ticket(
    ticket_id: str,
    request: TicketUpdateRequest,
    current_user: dict = Depends(require_roles("agent", "admin")),
):
    ticket = get_ticket(ticket_id)

    if ticket is None:
        raise HTTPException(
            status_code=404,
            detail="Ticket not found",
        )

    update_data = request.model_dump(exclude_unset=True)

    if not update_data:
        raise HTTPException(
            status_code=422,
            detail="At least one field is required",
        )

    if "status" in update_data:
        allowed_statuses = {
            "open",
            "in_progress",
            "resolved",
            "closed",
        }

        if update_data["status"] not in allowed_statuses:
            raise HTTPException(
                status_code=422,
                detail="Invalid ticket status",
            )

        ticket_status[ticket_id] = update_data["status"]

    if "owner_id" in update_data:
        ticket_owners[ticket_id] = update_data["owner_id"]

    create_audit_log(
        user_id=current_user["user_id"],
        action="ticket_updated",
        resource="ticket",
        resource_id=ticket_id,
    )

    return build_ticket_response(ticket)


@router.post(
    "/{ticket_id}/escalate",
    response_model=TicketEscalationResponse,
    status_code=201,
)
def escalate_ticket(
    ticket_id: str,
    request: TicketEscalationRequest,
    current_user: dict = Depends(require_roles("agent", "admin")),
    idempotency_key: str = Header(
        min_length=1,
        max_length=100,
        alias="Idempotency-Key",
    ),
):
    ticket = get_ticket(ticket_id)

    if ticket is None:
        raise HTTPException(
            status_code=404,
            detail="Ticket not found",
        )

    escalation, result = create_ticket_escalation_idempotent(
        ticket_id=ticket_id,
        assigned_to=request.assigned_to,
        team=request.team,
        reason=request.reason,
        user_id=current_user["user_id"],
        idempotency_key=idempotency_key,
    )

    if result == "key_conflict":
        raise HTTPException(
            status_code=409,
            detail="Idempotency key was already used with a different request",
        )

    if result == "already_escalated":
        raise HTTPException(
            status_code=409,
            detail="Ticket is already escalated",
        )

    if result == "created":
        create_audit_log(
            user_id=current_user["user_id"],
            action="ticket_escalated",
            resource="ticket",
            resource_id=ticket_id,
        )

    return TicketEscalationResponse(
        ticket_id=escalation.ticket_id,
        assigned_to=escalation.assigned_to,
        team=escalation.team,
        reason=escalation.reason,
        status=escalation.status,
        created_at=escalation.created_at,
    )


@router.post(
    "/{ticket_id}/draft",
    response_model=DraftJobCreateResponse,
    status_code=202,
)
def start_draft_generation(
    ticket_id: str,
    background_tasks: BackgroundTasks,
    current_user: dict = Depends(require_roles("agent", "admin")),
    idempotency_key: str = Header(
        min_length=1,
        max_length=100,
        alias="Idempotency-Key",
    ),
):
    ticket = get_ticket(ticket_id)

    if ticket is None:
        raise HTTPException(
            status_code=404,
            detail="Ticket not found",
        )

    job, created = create_draft_job_idempotent(
        ticket_id=ticket_id,
        user_id=current_user["user_id"],
        idempotency_key=idempotency_key,
    )

    if job is None:
        raise HTTPException(
            status_code=409,
            detail="Idempotency key was already used with a different request",
        )

    if created:
        create_audit_log(
            user_id=current_user["user_id"],
            action="draft_generation_requested",
            resource="draft_job",
            resource_id=job["job_id"],
        )

        background_tasks.add_task(
            process_draft_job,
            job["job_id"],
        )

    return DraftJobCreateResponse(
        job_id=job["job_id"],
        ticket_id=job["ticket_id"],
        status=job["status"],
        message="Draft generation job accepted",
    )


@drafts_router.get(
    "/{job_id}",
    response_model=DraftJobStatusResponse,
)
def get_draft_job_status(
    job_id: str,
    current_user: dict = Depends(require_roles("agent", "admin")),
):
    job = get_draft_job(job_id)

    if job is None:
        raise HTTPException(
            status_code=404,
            detail="Draft job not found",
        )

    return DraftJobStatusResponse(**job)


@drafts_router.post(
    "/{job_id}/feedback",
    response_model=DraftFeedbackResponse,
    status_code=201,
)
def submit_draft_feedback(
    job_id: str,
    request: DraftFeedbackRequest,
    current_user: dict = Depends(require_roles("agent", "admin")),
    idempotency_key: str = Header(
        min_length=1,
        max_length=100,
        alias="Idempotency-Key",
    ),
):
    job = get_draft_job(job_id)

    if job is None:
        raise HTTPException(
            status_code=404,
            detail="Draft job not found",
        )

    if job["status"] != "completed":
        raise HTTPException(
            status_code=409,
            detail="Feedback can only be submitted for completed draft jobs",
        )

    feedback, result = create_draft_feedback_idempotent(
        job_id=job_id,
        ticket_id=job["ticket_id"],
        status=request.status,
        edited_draft=request.edited_draft,
        comments=request.comments,
        user_id=current_user["user_id"],
        idempotency_key=idempotency_key,
    )

    if result == "key_conflict":
        raise HTTPException(
            status_code=409,
            detail="Idempotency key was already used with a different request",
        )

    if result == "already_submitted":
        raise HTTPException(
            status_code=409,
            detail="Feedback has already been submitted for this draft",
        )

    if result == "created":
        create_audit_log(
            user_id=current_user["user_id"],
            action="draft_feedback_submitted",
            resource="draft_feedback",
            resource_id=feedback["feedback_id"],
        )

    return DraftFeedbackResponse(**feedback)
