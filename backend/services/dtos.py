from datetime import date as Date, datetime
from typing import Any, Literal
from uuid import UUID

from pydantic import BaseModel, ConfigDict, Field


class ContactResponse(BaseModel):
    contact_id: str
    name: str | None = None
    email: str | None = None
    job_title: str | None = None
    decision_maker_flag: bool | None = None
    is_primary_contact: bool | None = None

    model_config = ConfigDict(from_attributes=True)


class CustomerProfileResponse(BaseModel):
    account_id: str
    account_name: str
    industry: str | None = None
    company_size: int | None = None
    plan: str | None = None
    contract_value: float | None = None
    renewal_date: Date | None = None
    account_status: str | None = None

    contacts: list[ContactResponse] = Field(default_factory=list)

    model_config = ConfigDict(from_attributes=True)


class TicketResponse(BaseModel):
    ticket_id: str
    account_id: str

    subject: str | None = None
    status: str | None = None
    priority: str | None = None

    created_at: datetime | None = None
    resolved_at: datetime | None = None

    model_config = ConfigDict(from_attributes=True)


class CustomerTicketsResponse(BaseModel):
    customer_id: str
    ticket_count: int
    tickets: list[TicketResponse]

    model_config = ConfigDict(from_attributes=True)


class SubscriptionResponse(BaseModel):
    subscription_id: str
    account_id: str
    plan: str | None = None
    contract_value: float | None = None
    renewal_date: Date | None = None
    status: str | None = None

    model_config = ConfigDict(from_attributes=True)


class SubscriptionListResponse(BaseModel):
    account_id: str
    subscriptions: list[SubscriptionResponse]

    model_config = ConfigDict(from_attributes=True)


# class InvoiceResponse(BaseModel):
#     invoice_id: str
#     account_id: str
#     amount: float | None = None
#     due_date: Date | None = None
#     status: str | None = None

#     model_config = ConfigDict(from_attributes=True)


# class InvoiceListResponse(BaseModel):
#     account_id: str
#     invoices: list[InvoiceResponse]

#     model_config = ConfigDict(from_attributes=True)




class BillingEventResponse(BaseModel):
    event_id: str
    account_id: str
    invoice_id: str | None = None
    event_type: str | None = None
    event_description: str | None = None
    created_at: datetime | None = None

    model_config = ConfigDict(from_attributes=True)


class BillingEventListResponse(BaseModel):
    account_id: str
    billing_events: list[BillingEventResponse]

    model_config = ConfigDict(from_attributes=True)


# class UsageEventResponse(BaseModel):
#     event_id: str
#     account_id: str
#     timestamp: datetime | None = None
#     event_name: str | None = None

#     model_config = ConfigDict(from_attributes=True)


# class UsageEventListResponse(BaseModel):
#     account_id: str
#     usage_events: list[UsageEventResponse]

#     model_config = ConfigDict(from_attributes=True)


# =========================================================
# Usage Analytics
# =========================================================

class UsageEngagement(BaseModel):
    total_events: int
    active_days: int
    events_per_active_day: float
    first_activity: datetime | None = None
    last_activity: datetime | None = None
    days_since_last_activity: int | None = None


class UsageActivityTrend(BaseModel):
    last_30_days: int
    previous_30_days: int
    change_pct: float
    direction: Literal[
        "increasing",
        "declining",
        "stable",
    ]


class FeatureAdoption(BaseModel):
    used: bool
    event_count: int


class MonthlyActivity(BaseModel):
    month: str
    events: int


class TopActivity(BaseModel):
    event: str
    count: int


class RecentActivity(BaseModel):
    event: str
    timestamp: datetime


class UsageAnalyticsResponse(BaseModel):
    account_id: str

    engagement: UsageEngagement

    activity_trend: UsageActivityTrend

    event_breakdown: dict[str, int]

    top_activities: list[TopActivity]

    feature_adoption: dict[str, FeatureAdoption]

    monthly_activity: list[MonthlyActivity]

    recent_activity: list[RecentActivity]


# =========================================================
# Billing Analytics
# =========================================================

class BillingSummary(BaseModel):
    total_invoices: int
    total_invoiced_amount: float
    paid_amount: float
    outstanding_amount: float
    average_invoice_amount: float


class BillingPaymentBehavior(BaseModel):
    payment_rate_pct: float
    paid_invoice_count: int
    unpaid_invoice_count: int
    overdue_invoice_count: int
    overdue_amount: float


class InvoiceInfo(BaseModel):
    invoice_id: str
    amount: float
    due_date: Date
    status: str


class BillingAnalyticsResponse(BaseModel):
    account_id: str

    summary: BillingSummary

    status_breakdown: dict[str, int]

    payment_behavior: BillingPaymentBehavior

    invoice_extremes: dict[
        Literal["largest_invoice", "smallest_invoice"],
        InvoiceInfo,
    ]

    latest_invoice: InvoiceInfo | None = None

    invoices: list[InvoiceInfo] | None = None


class EmailResponse(BaseModel):
    email_id: str
    account_id: str
    timestamp: datetime | None = None
    subject: str | None = None
    body: str | None = None

    model_config = ConfigDict(from_attributes=True)


class EmailListResponse(BaseModel):
    account_id: str
    emails: list[EmailResponse]

    model_config = ConfigDict(from_attributes=True)


class MeetingResponse(BaseModel):
    meeting_id: str
    account_id: str
    date: Date | None = None
    notes: str | None = None

    model_config = ConfigDict(from_attributes=True)


class MeetingListResponse(BaseModel):
    account_id: str
    meetings: list[MeetingResponse]

    model_config = ConfigDict(from_attributes=True)


class CallTranscriptResponse(BaseModel):
    call_id: str
    account_id: str
    date: Date | None = None
    transcript: str | None = None

    model_config = ConfigDict(from_attributes=True)


class CallTranscriptListResponse(BaseModel):
    account_id: str
    call_transcripts: list[CallTranscriptResponse]

    model_config = ConfigDict(from_attributes=True)


class CSMNoteResponse(BaseModel):
    note_id: str
    account_id: str
    created_at: datetime | None = None
    note: str | None = None

    model_config = ConfigDict(from_attributes=True)


class CSMNoteListResponse(BaseModel):
    account_id: str
    csm_notes: list[CSMNoteResponse]

    model_config = ConfigDict(from_attributes=True)


class TicketMessageResponse(BaseModel):
    message_id: str
    ticket_id: str
    sender_type: str | None = None
    timestamp: datetime | None = None
    message_body: str | None = None

    model_config = ConfigDict(from_attributes=True)


class TicketMessageListResponse(BaseModel):
    ticket_id: str
    ticket_messages: list[TicketMessageResponse]

    model_config = ConfigDict(from_attributes=True)


class CustomerSummaryResponse(BaseModel):
    customer_id: str

    open_tickets: int
    closed_tickets: int

    usage_last_30_days: int

    monthly_revenue: float | None = None

    renewal_in_days: int | None = None

    health_score: int

    risk_tier: str

    model_config = ConfigDict(from_attributes=True)


class SemanticRetrieverResponse(BaseModel):
    customer_id: str

    ticket_id: str
    subject: str
    description: str
    relevance_score: float


class SemanticRetrieverResult(BaseModel):
    results: list[SemanticRetrieverResponse] | None = None

    model_config = ConfigDict(from_attributes=True)


class FuzzyResponse(BaseModel):
    account_name: str
    account_id: str
    similarity_score: float


class AgentResponse(BaseModel):
    response: str


class ChatRequest(BaseModel):
    message: str
    thread_id: str


class ConvResponseSchema(BaseModel):
    id: UUID
    user_id: int
    title: str | None
    created_at: datetime
    updated_at: datetime

    model_config = ConfigDict(from_attributes=True)


class Message(BaseModel):
    role: Literal["user", "assistant"]
    content: str


class ConversationHistory(BaseModel):
    id: str
    title: str | None
    created_at: datetime
    updated_at: datetime
    messages: list[Message]


# ─── Churn Risk Score DTOs ────────────────────

class ChurnSignal(BaseModel):
    """One dimension of the composite churn risk score."""
    name: str
    score: int
    weight: float
    details: dict[str, Any]


class ChurnRiskResponse(BaseModel):
    """Full churn risk assessment for a single account."""
    account_id: str
    account_name: str
    composite_score: int
    risk_tier: str
    signals: list[ChurnSignal]
    renewal_date: Date | None = None
    contract_value: float | None = None


class AtRiskAccountResponse(BaseModel):
    """Summary of an at-risk account for list views."""
    account_id: str
    account_name: str
    composite_score: int
    risk_tier: str
    top_risk_signal: str


class ActionDecision(BaseModel):
    type: Literal["approve", "edit", "reject"]
    action_index: int | None = None
    changes: dict | None = None


class ResumeRequest(BaseModel):
    thread_id: str
    decisions: list[ActionDecision]