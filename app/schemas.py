from datetime import datetime
from decimal import Decimal
from typing import Literal

from pydantic import BaseModel, Field, model_validator


class LoginRequest(BaseModel):
    user_id: str = Field(min_length=1, max_length=100)
    password: str = Field(min_length=8, max_length=128)


class TokenResponse(BaseModel):
    access_token: str
    token_type: str = "bearer"
    expires_in: int


class TicketCreateRequest(BaseModel):
    order_number: str = Field(min_length=1, max_length=50)
    message: str = Field(min_length=1, max_length=5000)
    category: str = Field(min_length=1, max_length=50)


class TicketUpdateRequest(BaseModel):
    status: str | None = Field(default=None, max_length=30)
    owner_id: str | None = Field(default=None, max_length=100)


class TicketResponse(BaseModel):
    ticket_id: str
    customer_id: str
    order_number: str
    message: str
    category: str
    status: str
    owner_id: str | None = None
    created_at: datetime


class TicketListResponse(BaseModel):
    total: int
    tickets: list[TicketResponse]


class DraftJobCreateResponse(BaseModel):
    job_id: str
    ticket_id: str
    status: str
    message: str


class DraftJobStatusResponse(BaseModel):
    job_id: str
    ticket_id: str
    status: str
    draft: str | None = None
    error: str | None = None
    created_at: datetime


class DraftFeedbackRequest(BaseModel):
    status: Literal["accepted", "edited", "rejected"]
    edited_draft: str | None = Field(default=None, max_length=5000)
    comments: str | None = Field(default=None, max_length=1000)

    @model_validator(mode="after")
    def validate_edited_draft(self):
        if self.status == "edited" and not self.edited_draft:
            raise ValueError("Edited draft is required when status is edited")

        return self


class DraftFeedbackResponse(BaseModel):
    feedback_id: str
    job_id: str
    ticket_id: str
    status: str
    edited_draft: str | None = None
    comments: str | None = None
    created_at: datetime


class OrderResponse(BaseModel):
    order_number: str
    customer_id: str
    product_name: str
    quantity: int
    total_amount: Decimal
    order_status: str


class RefundCheckRequest(BaseModel):
    order_number: str
    product_category: str
    purchase_date: datetime
    request_date: datetime
    reason: str


class RefundCheckResponse(BaseModel):
    eligible: bool
    amount: str
    currency: str = "INR"
    reason: str
    requires_manual_review: bool


class RefundProposalCreateRequest(RefundCheckRequest):
    pass


class RefundProposalResponse(BaseModel):
    proposal_id: str
    order_number: str
    customer_id: str
    amount: str
    currency: str = "INR"
    reason: str
    rule_code: str
    status: str
    created_at: datetime


class RefundProposalDecisionRequest(BaseModel):
    decision: Literal["approved", "rejected"]


class RefundProposalDecisionResponse(BaseModel):
    proposal_id: str
    order_number: str
    customer_id: str
    amount: str
    currency: str = "INR"
    decision: str
    reason: str
    rule_code: str
    created_at: datetime


class TicketEscalationRequest(BaseModel):
    assigned_to: str | None = Field(default=None, max_length=100)
    team: str = Field(min_length=1, max_length=100)
    reason: str = Field(min_length=1, max_length=1000)


class TicketEscalationResponse(BaseModel):
    ticket_id: str
    assigned_to: str | None = None
    team: str
    reason: str
    status: str
    created_at: datetime


class AuditLogResponse(BaseModel):
    audit_id: str
    user_id: str
    action: str
    resource: str
    resource_id: str
    timestamp: datetime
