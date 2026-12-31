from dataclasses import dataclass
from datetime import date, datetime
from decimal import Decimal


@dataclass
class Ticket:
    ticket_id: str
    customer_id: str
    order_number: str
    message: str
    category: str
    created_at: datetime


@dataclass
class Order:
    order_number: str
    customer_id: str
    product_name: str
    quantity: int
    total_amount: Decimal
    order_status: str


@dataclass
class Policy:
    code: str
    version: str
    valid_from: date
    valid_until: date
    category: str


@dataclass
class RefundDecision:
    ticket_id: str
    eligible: bool
    amount: Decimal
    reason: str
    requires_manual_review: bool


@dataclass
class RefundProposal:
    proposal_id: str
    order_number: str
    customer_id: str
    amount: Decimal
    reason: str
    rule_code: str
    status: str
    created_at: datetime


@dataclass
class TicketEscalation:
    ticket_id: str
    assigned_to: str | None
    team: str
    reason: str
    status: str
    created_at: datetime
