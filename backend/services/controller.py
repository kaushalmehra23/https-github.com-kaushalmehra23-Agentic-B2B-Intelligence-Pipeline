from datetime import date, datetime
from uuid import UUID
from fastapi import HTTPException, Request
from rapidfuzz import process
from sqlalchemy.orm import Session, selectinload
from backend.services.dtos import (
    BillingAnalyticsResponse, BillingPaymentBehavior, BillingSummary, CustomerProfileResponse, CustomerSummaryResponse, CustomerTicketsResponse, FeatureAdoption, 
    FuzzyResponse, InvoiceInfo, MonthlyActivity, RecentActivity, ResumeRequest, SemanticRetrieverResponse, SemanticRetrieverResult,
    SubscriptionListResponse, BillingEventListResponse, TopActivity, UsageActivityTrend, UsageAnalyticsResponse, UsageEngagement, EmailListResponse, MeetingListResponse, 
    CallTranscriptListResponse, CSMNoteListResponse, TicketMessageListResponse
)
from backend.services.model import Conversation
from backend.user.model import UserModel
from backend.utils.helper import save_msg
from backend.utils.schema import MessageSchema
from logger import logging
from db_scripts.tables import (
    Account, Contact, Ticket, TicketMessage, UsageEvent, Subscription, 
    Invoice, BillingEvent, Email, Meeting, CallTranscript, CSMNote
)
from rag.retrievers.semantic import dense_retriever
from rag.vector_store.embeddings import EmbeddingManager
import json
from fastapi.responses import StreamingResponse
from langchain_core.messages import HumanMessage
from agentic.agents_state import AgentState
from backend.services.dtos import ChatRequest
from langgraph.types import Command

def get_profile(customer_id: str, db: Session) -> CustomerProfileResponse:
    account = (
        db.query(Account)
        .filter(Account.account_id == customer_id)
        .first()
    )

    if not account:
        raise HTTPException(
            status_code=404,
            detail="Customer not found"
        )

    contacts = (
        db.query(Contact)
        .filter(Contact.account_id == customer_id)
        .all()
    )

    return CustomerProfileResponse(
        account_id = account.account_id,
        account_name = account.account_name,
        industry = account.industry,
        company_size = account.company_size,
        plan = account.plan,
        contract_value = account.contract_value,
        renewal_date = account.renewal_date,
        account_status = account.account_status,
        contacts = contacts
    )
    
    
def get_tickets(customer_id: str, db: Session) -> CustomerTicketsResponse:
    tickets = (
        db.query(Ticket)
        .filter(Ticket.account_id == customer_id)
        .all()
    )

    return CustomerTicketsResponse(
        customer_id = customer_id,
        ticket_count = len(tickets),
        tickets = tickets
    )

def update_ticket(ticket_id: str, new_status: str, internal_note: str | None, db: Session) -> bool:
    try:
        ticket = db.query(Ticket).filter(Ticket.ticket_id == ticket_id).first()
        if not ticket:
            logging.error(f"Ticket {ticket_id} not found for update.")
            return False
            
        ticket.status = new_status
        if internal_note:
            # If the Ticket table doesn't have an internal_note field, we could log it or append it to the description
            # Assuming there is a notes or description field we could append to if needed, 
            # but for now we'll just log it if there's no dedicated column.
            logging.info(f"Adding internal note to {ticket_id}: {internal_note}")
            if hasattr(ticket, 'description') and ticket.description:
                ticket.description += f"\n\n[Internal Note]: {internal_note}"
            elif hasattr(ticket, 'description'):
                ticket.description = f"[Internal Note]: {internal_note}"
                
        db.commit()
        return True
    except Exception as e:
        db.rollback()
        logging.error(f"Failed to update ticket {ticket_id}: {e}")
        return False

def get_subscription(account_id: str, db: Session) -> SubscriptionListResponse:
    subs = db.query(Subscription).filter(Subscription.account_id == account_id).all()
    return SubscriptionListResponse(account_id=account_id, subscriptions=subs)

# def get_invoices(account_id: str, db: Session) -> InvoiceListResponse:
#     invs = db.query(Invoice).filter(Invoice.account_id == account_id).all()
#     return InvoiceListResponse(account_id=account_id, invoices=invs)


def get_invoice_analytics(
    account_id: str,
    db: Session,
    include_invoices: bool = False,
) -> BillingAnalyticsResponse:

    invoices = (
        db.query(Invoice)
        .filter(
            Invoice.account_id == account_id
        )
        .order_by(
            Invoice.due_date.desc()
        )
        .all()
    )

    # ---------------------------------------------------------
    # No invoices
    # ---------------------------------------------------------

    if not invoices:
        return BillingAnalyticsResponse(
            account_id=account_id,

            summary=BillingSummary(
                total_invoices=0,
                total_invoiced_amount=0,
                paid_amount=0,
                outstanding_amount=0,
                average_invoice_amount=0,
            ),

            status_breakdown={},

            payment_behavior=BillingPaymentBehavior(
                payment_rate_pct=0,
                paid_invoice_count=0,
                unpaid_invoice_count=0,
                overdue_invoice_count=0,
                overdue_amount=0,
            ),

            invoice_extremes={},

            latest_invoice=None,

            invoices=[] if include_invoices else None,
        )

    # ---------------------------------------------------------
    # Basic calculations
    # ---------------------------------------------------------

    total_invoices = len(invoices)

    total_amount = sum(
        invoice.amount
        for invoice in invoices
    )

    paid_invoices = [
        invoice
        for invoice in invoices
        if invoice.status.lower() == "paid"
    ]

    unpaid_invoices = [
        invoice
        for invoice in invoices
        if invoice.status.lower() != "paid"
    ]

    paid_amount = sum(
        invoice.amount
        for invoice in paid_invoices
    )

    outstanding_amount = sum(
        invoice.amount
        for invoice in unpaid_invoices
    )

    average_invoice_amount = (
        total_amount / total_invoices
    )

    # ---------------------------------------------------------
    # Status breakdown
    # ---------------------------------------------------------

    status_breakdown: dict[str, int] = {}

    for invoice in invoices:

        status = invoice.status.lower()

        status_breakdown[status] = (
            status_breakdown.get(status, 0) + 1
        )

    # ---------------------------------------------------------
    # Payment rate
    # ---------------------------------------------------------

    payment_rate = (
        len(paid_invoices)
        / total_invoices
    ) * 100

    # ---------------------------------------------------------
    # Largest / smallest
    # ---------------------------------------------------------

    largest_invoice = max(
        invoices,
        key=lambda invoice: invoice.amount,
    )

    smallest_invoice = min(
        invoices,
        key=lambda invoice: invoice.amount,
    )

    # ---------------------------------------------------------
    # Latest invoice
    # ---------------------------------------------------------

    latest_invoice = max(
        invoices,
        key=lambda invoice: invoice.due_date,
    )

    # ---------------------------------------------------------
    # Overdue
    # ---------------------------------------------------------

    # today = date.today()
    today = date(2026, 5, 31)

    overdue_invoices = [
        invoice
        for invoice in invoices
        if invoice.status.lower() != "paid"
        and invoice.due_date < today
    ]

    overdue_amount = sum(
        invoice.amount
        for invoice in overdue_invoices
    )

    # ---------------------------------------------------------
    # Helper
    # ---------------------------------------------------------

    def to_invoice_info(invoice: Invoice) -> InvoiceInfo:
        return InvoiceInfo(
            invoice_id=invoice.invoice_id,
            amount=invoice.amount,
            due_date=invoice.due_date,
            status=invoice.status,
        )

    # ---------------------------------------------------------
    # Optional raw invoices
    # ---------------------------------------------------------

    invoice_data = None

    if include_invoices:
        invoice_data = [
            to_invoice_info(invoice)
            for invoice in invoices
        ]

    # ---------------------------------------------------------
    # Return Pydantic model
    # ---------------------------------------------------------

    return BillingAnalyticsResponse(
        account_id=account_id,

        summary=BillingSummary(
            total_invoices=total_invoices,
            total_invoiced_amount=round(
                total_amount,
                2,
            ),
            paid_amount=round(
                paid_amount,
                2,
            ),
            outstanding_amount=round(
                outstanding_amount,
                2,
            ),
            average_invoice_amount=round(
                average_invoice_amount,
                2,
            ),
        ),

        status_breakdown=status_breakdown,

        payment_behavior=BillingPaymentBehavior(
            payment_rate_pct=round(
                payment_rate,
                2,
            ),
            paid_invoice_count=len(
                paid_invoices
            ),
            unpaid_invoice_count=len(
                unpaid_invoices
            ),
            overdue_invoice_count=len(
                overdue_invoices
            ),
            overdue_amount=round(
                overdue_amount,
                2,
            ),
        ),

        invoice_extremes={
            "largest_invoice": to_invoice_info(
                largest_invoice
            ),
            "smallest_invoice": to_invoice_info(
                smallest_invoice
            ),
        },

        latest_invoice=to_invoice_info(
            latest_invoice
        ),

        invoices=invoice_data,
    )



def get_billing_events(account_id: str, db: Session) -> BillingEventListResponse:
    events = db.query(BillingEvent).filter(BillingEvent.account_id == account_id).all()
    return BillingEventListResponse(account_id=account_id, billing_events=events)

# def get_usage_events(account_id: str, db: Session) -> UsageEventListResponse:
#     events = db.query(UsageEvent).filter(UsageEvent.account_id == account_id).all()
#     return UsageEventListResponse(account_id=account_id, usage_events=events)


from datetime import datetime, timedelta, timezone

from sqlalchemy import func
from sqlalchemy.orm import Session


def get_usage_analytics(
    account_id: str,
    db: Session,
    trend_months: int = 6,
    recent_events_limit: int = 20,
) -> UsageAnalyticsResponse:

    # For testing
    # now = datetime.now(timezone.utc)
    now = datetime(2026, 5, 31, 22, 30, 0, tzinfo=timezone.utc)

    # ---------------------------------------------------------
    # 1. Basic usage statistics
    # ---------------------------------------------------------

    stats = (
        db.query(
            func.count(
                UsageEvent.event_id
            ).label("total_events"),

            func.count(
                func.distinct(
                    func.date(
                        UsageEvent.timestamp
                    )
                )
            ).label("active_days"),

            func.min(
                UsageEvent.timestamp
            ).label("first_activity"),

            func.max(
                UsageEvent.timestamp
            ).label("last_activity"),
        )
        .filter(
            UsageEvent.account_id == account_id
        )
        .one()
    )

    total_events = stats.total_events or 0
    active_days = stats.active_days or 0
    first_activity = stats.first_activity
    last_activity = stats.last_activity

    # ---------------------------------------------------------
    # 2. Event distribution
    # ---------------------------------------------------------

    event_rows = (
        db.query(
            UsageEvent.event_name,
            func.count(
                UsageEvent.event_id
            ).label("count"),
        )
        .filter(
            UsageEvent.account_id == account_id
        )
        .group_by(
            UsageEvent.event_name
        )
        .order_by(
            func.count(
                UsageEvent.event_id
            ).desc()
        )
        .all()
    )

    event_breakdown = {
        row.event_name: row.count
        for row in event_rows
    }

    # ---------------------------------------------------------
    # 3. Recent vs previous activity
    # ---------------------------------------------------------

    last_30_days = now - timedelta(days=30)
    previous_30_days = now - timedelta(days=60)

    recent_events = (
        db.query(
            func.count(UsageEvent.event_id)
        )
        .filter(
            UsageEvent.account_id == account_id,
            UsageEvent.timestamp >= last_30_days,
        )
        .scalar()
    ) or 0

    previous_events = (
        db.query(
            func.count(UsageEvent.event_id)
        )
        .filter(
            UsageEvent.account_id == account_id,
            UsageEvent.timestamp >= previous_30_days,
            UsageEvent.timestamp < last_30_days,
        )
        .scalar()
    ) or 0

    if previous_events > 0:
        activity_change_pct = (
            (recent_events - previous_events)
            / previous_events
        ) * 100
    elif recent_events > 0:
        activity_change_pct = 100.0
    else:
        activity_change_pct = 0.0

    if activity_change_pct > 20:
        activity_trend = "increasing"
    elif activity_change_pct < -20:
        activity_trend = "declining"
    else:
        activity_trend = "stable"

    # ---------------------------------------------------------
    # 4. Monthly activity
    # ---------------------------------------------------------

    trend_start = (
        now.replace(day=1)
        - timedelta(days=trend_months * 31)
    )

    monthly_rows = (
        db.query(
            func.date_trunc(
                "month",
                UsageEvent.timestamp,
            ).label("month"),

            func.count(
                UsageEvent.event_id
            ).label("count"),
        )
        .filter(
            UsageEvent.account_id == account_id,
            UsageEvent.timestamp >= trend_start,
        )
        .group_by("month")
        .order_by("month")
        .all()
    )

    monthly_activity = [
        MonthlyActivity(
            month=row.month.strftime("%Y-%m"),
            events=row.count,
        )
        for row in monthly_rows
    ]

    # ---------------------------------------------------------
    # 5. Feature adoption
    # ---------------------------------------------------------

    feature_mapping = {
        "workflows": [
            "workflow_created",
            "workflow_executed",
        ],
        "reports": [
            "report_created",
        ],
        "api": [
            "api_call",
        ],
        "exports": [
            "export_generated",
        ],
        "dashboard": [
            "dashboard_viewed",
        ],
        "team_collaboration": [
            "user_invited",
        ],
    }

    feature_adoption = {}

    for feature, events in feature_mapping.items():

        count = sum(
            event_breakdown.get(event, 0)
            for event in events
        )

        feature_adoption[feature] = FeatureAdoption(
            used=count > 0,
            event_count=count,
        )

    # ---------------------------------------------------------
    # 6. Usage intensity
    # ---------------------------------------------------------

    events_per_active_day = (
        total_events / active_days
        if active_days > 0
        else 0
    )

    # ---------------------------------------------------------
    # 7. Days since last activity
    # ---------------------------------------------------------

    if last_activity:

        if last_activity.tzinfo is None:
            comparison_time = now.replace(
                tzinfo=None
            )
        else:
            comparison_time = now

        days_since_last_activity = (
            comparison_time - last_activity
        ).days

    else:
        days_since_last_activity = None

    # ---------------------------------------------------------
    # 8. Recent activity
    # ---------------------------------------------------------

    recent_rows = (
        db.query(
            UsageEvent.event_name,
            UsageEvent.timestamp,
        )
        .filter(
            UsageEvent.account_id == account_id
        )
        .order_by(
            UsageEvent.timestamp.desc()
        )
        .limit(recent_events_limit)
        .all()
    )

    recent_activity = [
        RecentActivity(
            event=row.event_name,
            timestamp=row.timestamp,
        )
        for row in recent_rows
    ]

    # ---------------------------------------------------------
    # 9. Top activities
    # ---------------------------------------------------------

    top_events = [
        TopActivity(
            event=row.event_name,
            count=row.count,
        )
        for row in event_rows[:5]
    ]

    # ---------------------------------------------------------
    # 10. Return Pydantic model
    # ---------------------------------------------------------

    return UsageAnalyticsResponse(
        account_id=account_id,

        engagement=UsageEngagement(
            total_events=total_events,
            active_days=active_days,
            events_per_active_day=round(
                events_per_active_day,
                2,
            ),
            first_activity=first_activity,
            last_activity=last_activity,
            days_since_last_activity=(
                days_since_last_activity
            ),
        ),

        activity_trend=UsageActivityTrend(
            last_30_days=recent_events,
            previous_30_days=previous_events,
            change_pct=round(
                activity_change_pct,
                2,
            ),
            direction=activity_trend,
        ),

        event_breakdown=event_breakdown,

        top_activities=top_events,

        feature_adoption=feature_adoption,

        monthly_activity=monthly_activity,

        recent_activity=recent_activity,
    )



# def get_emails(account_id: str, db: Session) -> EmailListResponse:
#     emails = db.query(Email).filter(Email.account_id == account_id).all()
#     return EmailListResponse(account_id=account_id, emails=emails)

# def get_meetings(account_id: str, db: Session) -> MeetingListResponse:
#     meetings = db.query(Meeting).filter(Meeting.account_id == account_id).all()
#     return MeetingListResponse(account_id=account_id, meetings=meetings)

# def get_call_transcripts(account_id: str, db: Session) -> CallTranscriptListResponse:
#     transcripts = db.query(CallTranscript).filter(CallTranscript.account_id == account_id).all()
#     return CallTranscriptListResponse(account_id=account_id, call_transcripts=transcripts)

# def get_csm_notes(account_id: str, db: Session) -> CSMNoteListResponse:
#     notes = db.query(CSMNote).filter(CSMNote.account_id == account_id).all()
#     return CSMNoteListResponse(account_id=account_id, csm_notes=notes)


def get_emails(account_id: str, db: Session) -> EmailListResponse:
    emails = (
        db.query(Email)
        .filter(Email.account_id == account_id)
        .order_by(Email.timestamp.desc())
        .limit(5)
        .all()
    )
    return EmailListResponse(account_id=account_id, emails=emails)

def get_meetings(account_id: str, db: Session) -> MeetingListResponse:
    meetings = (
        db.query(Meeting)
        .filter(Meeting.account_id == account_id)
        .order_by(Meeting.date.desc())
        .limit(5)
        .all()
    )
    return MeetingListResponse(account_id=account_id, meetings=meetings)

def get_call_transcripts(account_id: str, db: Session) -> CallTranscriptListResponse:
    transcripts = (db.query(CallTranscript)
    .filter(CallTranscript.account_id == account_id)
    .order_by(CallTranscript.date.desc())
    .limit(5)
    .all()
    )
    return CallTranscriptListResponse(account_id=account_id, call_transcripts=transcripts)

def get_csm_notes(account_id: str, db: Session) -> CSMNoteListResponse:
    notes = (
        db.query(CSMNote)
        .filter(CSMNote.account_id == account_id)
        .order_by(CSMNote.created_at.desc())
        .limit(5)
        .all()
    )

    return CSMNoteListResponse(
        account_id=account_id,
        csm_notes=notes,
    )

def get_ticket_messages(ticket_id: str, db: Session) -> TicketMessageListResponse:
    msgs = db.query(TicketMessage).filter(TicketMessage.ticket_id == ticket_id).all()
    return TicketMessageListResponse(ticket_id=ticket_id, ticket_messages=msgs)

def get_summary(customer_id: str, db: Session) -> CustomerSummaryResponse:
    open_tickets = (
        db.query(Ticket)
        .filter(
            Ticket.account_id == customer_id,
            Ticket.status.ilike("open")
        )
        .count()
    )
    closed_tickets = (
        db.query(Ticket)
        .filter(
            Ticket.account_id == customer_id,
            Ticket.status.ilike("closed")
        )
        .count()
    )
    
    in_progress_tickets = (
        db.query(Ticket)
        .filter(
            Ticket.account_id == customer_id,
            Ticket.status.ilike("in_progress")
        )
        .count()
    )

    health_score = 100

    if open_tickets > 5:
        health_score -= 20

    risk_tier = (
        "high"
        if health_score < 50
        else "medium"
        if health_score < 80
        else "low"
    )

    return CustomerSummaryResponse(
        customer_id = customer_id,
        open_tickets = open_tickets,
        closed_tickets = closed_tickets,
        in_progress_tickets = in_progress_tickets,
        usage_last_30_days = 0,
        monthly_revenue = None,
        renewal_in_days = None,
        health_score = health_score,
        risk_tier = risk_tier
    )


def semantic_retriever(embedding_manager: EmbeddingManager, query: str, db: Session) -> SemanticRetrieverResult:
    try:
        retrieved_docs = dense_retriever(query, embedding_manager, db)
    except Exception as e:
        logging.error(f"Could not generate embedding: {e}")
        raise HTTPException(status_code=404, detail=f"Could not generate embedding: {e}")
        
    docs = []
    
    for row in retrieved_docs:
        docs.append(SemanticRetrieverResponse(
            customer_id = row.account_id,
            ticket_id = row.ticket_id,
            subject = row.subject,
            description = row.description,
            relevance_score = 1 - row.distance
            ))
    
    return SemanticRetrieverResult(results = docs)


def fuzzy_match(query: str, db: Session) -> FuzzyResponse:
    
    accounts_data = db.query(Account).with_entities(Account.account_name, Account.account_id).all()
    company_db = dict(accounts_data)
    
    company_names = list(company_db.keys())
    
    result = process.extractOne(query, company_names)

    if result and result[1] > 80:

        return FuzzyResponse(
            account_name = result[0],
            account_id = company_db[result[0]],
            similarity_score = result[1]
        )
    else:
        logging.error(f"No account named {query}")
        raise HTTPException(status_code=404, detail=f"No account named {query}")
    


# Maps internal node names to user-friendly labels shown during processing
NODE_DISPLAY_NAMES = {
    "orchestrator": "Classifying query...",
    "customer_data_retriever": "Retrieving customer data...",
    "semantic_retriever": "Searching tickets...",
    "tools": "Querying database...",
    "collect_tool_result": "Collecting results...",
    "analyst": "Analyzing data...",
    "action_planner": "Planning actions...",
    "critic": "Reviewing quality...",
    "final_report_node": "Generating report...",
    "hitl_node": "Waiting for your approval...",
}
async def stream_agent_response(db: Session, req: Request, request: ChatRequest):
    state = AgentState(
        {
            "messages": [
                HumanMessage(content=request.message)
            ],
            "retry_count": 0,
        }
    )

    config = {
        "configurable": {
            "thread_id": request.thread_id
        }
    }
    
    #-------- Save user message ----------#
    
    message = MessageSchema(
        thread_id=request.thread_id,
        role="user",
        content=request.message
    )
    
    await save_msg(db, message)
    
    #---------------------------------#
    
    graph = req.app.state.graph
    
    assistant_response = []
    
    async def event_generator():
        try:
            active_node = None

            async for event in graph.astream_events(
                state,
                config=config,
                version="v2",
            ):
                kind = event["event"]

                # Send status updates when a new node starts executing
                if kind == "on_chain_start":
                    node_name = event.get("name", "")
                    if node_name in NODE_DISPLAY_NAMES:
                        active_node = node_name
                        yield (
                            f"data: {json.dumps({'type': 'status', 'node': node_name, 'message': NODE_DISPLAY_NAMES[node_name]})}\n\n"
                        )
                    
                    # #Checking for interrupt
                    # if node_name == "human_approval_node":
                    #     snapshot = await graph.aget_state(config)

                    #     if snapshot.interrupts:
                    #         interrupt_value = snapshot.interrupts[0].value

                    #         yield (
                    #             f"data: {json.dumps({
                    #                 'type': 'interrupt',
                    #                 'data': interrupt_value
                    #             })}\n\n"
                    #         )

                    #         return
                
                
                    
                # Stream only tokens from the final report generator
                if kind == "on_chat_model_stream":

                    # Check if this token comes from the final_report_node
                    tags = event.get("tags", [])
                    parent_ids = event.get("parent_ids", [])
                    node_name = event.get("name", "")

                    is_final_report = (
                        active_node == "final_report_node"
                        or "final_report_node" in tags
                    )

                    if is_final_report:
                        chunk = event["data"]["chunk"]
                        if getattr(chunk, "content", None):
                            assistant_response.append(chunk.content)
                            yield (
                                f"data: {json.dumps({'type': 'token', 'content': chunk.content})}\n\n"
            
                         )
            # Graph execution stopped — either completed or interrupted
            snapshot = await graph.aget_state(config)

            if snapshot.interrupts:
                interrupt_value = snapshot.interrupts[0].value

                yield (
                    f"data: {json.dumps({
                        'type': 'interrupt',
                        'data': interrupt_value
                    })}\n\n"
                )

                return

            # If there is no interrupt, graph completed normally
            # Graph completed successfully
            yield (
                f"data: {json.dumps({'type': 'done'})}\n\n"
            )
            
            #-------- Save assistant message ----------#
                
            message = MessageSchema(
                thread_id=request.thread_id,
                role="assistant",
                content="".join(assistant_response)
            )
            
            await save_msg(db, message)
            
            #---------------------------------#
        # except Exception:
        #     logging.exception("Error in agent stream")
        #     raise
        except Exception as e:
            logging.error(f"Error in agent stream: {e}")
            yield (
                f"data: {json.dumps({'type': 'error', 'message': str(e)})}\n\n"
            )

    return StreamingResponse(
        event_generator(),
        media_type="text/event-stream",
        headers={
            "Cache-Control": "no-cache",
            "Connection": "keep-alive",
        },
    )

async def new_chat(db: Session, user: UserModel) -> UUID:
    try:
        new_conv = Conversation(user_id = user.id)
        db.add(new_conv)
        db.commit()
        db.refresh(new_conv)
        
    except Exception as e:
        logging.error(f"Error while saving conversation: {e}")
        raise
    return new_conv.id


async def conversations(conv_id: str, db: Session, user: UserModel):
    
    try:
        conversation = (
            db.query(Conversation)
            .options(selectinload(Conversation.messages))
            .filter(
                Conversation.user_id == user.id,
                Conversation.id == UUID(conv_id)
                )
            .order_by(Conversation.updated_at.desc())
            .first()
        )
        return {
            "id": str(conversation.id),
            "title": conversation.title,
            "created_at": conversation.created_at,
            "updated_at": conversation.updated_at,
            "messages": [
                {
                    "id": str(msg.id),
                    "role": msg.role,
                    "content": msg.content,
                    "created_at": msg.created_at,
                }
                for msg in conversation.messages
            ]
        }

    except Exception as e:
        logging.error(f"Error loading conversations: {e}")
        raise


async def resume_agent_response(
    db: Session,
    req: Request,
    request: ResumeRequest,
):
    config = {
        "configurable": {
            "thread_id": request.thread_id
        }
    }

    graph = req.app.state.graph

    assistant_response = []

    async def event_generator():
        try:
            active_node = None

            async for event in graph.astream_events(
                Command(resume=request.decisions),
                config=config,
                version="v2",
            ):
                kind = event["event"]

                # -----------------------------
                # Node status updates
                # -----------------------------
                if kind == "on_chain_start":
                    node_name = event.get("name", "")

                    if node_name in NODE_DISPLAY_NAMES:
                        active_node = node_name

                        yield (
                            f"data: {json.dumps({
                                'type': 'status',
                                'node': node_name,
                                'message': NODE_DISPLAY_NAMES[node_name]
                            })}\n\n"
                        )

                # -----------------------------
                # Final report token streaming
                # -----------------------------
                if kind == "on_chat_model_stream":

                    tags = event.get("tags", [])

                    is_final_report = (
                        active_node == "final_report_node"
                        or "final_report_node" in tags
                    )

                    if is_final_report:
                        chunk = event["data"]["chunk"]

                        if getattr(chunk, "content", None):
                            assistant_response.append(chunk.content)

                            yield (
                                f"data: {json.dumps({
                                    'type': 'token',
                                    'content': chunk.content
                                })}\n\n"
                            )

            # -----------------------------------------
            # Graph execution finished/resolved
            # -----------------------------------------
            snapshot = await graph.aget_state(config)

            # If another interrupt occurred
            if snapshot.interrupts:

                interrupt_value = snapshot.interrupts[0].value

                yield (
                    f"data: {json.dumps({
                        'type': 'interrupt',
                        'data': interrupt_value
                    })}\n\n"
                )

                return

            # -----------------------------------------
            # Graph completed successfully
            # -----------------------------------------

            yield (
                f"data: {json.dumps({
                    'type': 'done'
                })}\n\n"
            )

            # -----------------------------------------
            # Save final assistant response
            # -----------------------------------------

            message = MessageSchema(
                thread_id=request.thread_id,
                role="assistant",
                content="".join(assistant_response)
            )

            await save_msg(db, message)

        except Exception as e:
            logging.exception("Error while resuming agent")

            yield (
                f"data: {json.dumps({
                    'type': 'error',
                    'message': str(e)
                })}\n\n"
            )

    return StreamingResponse(
        event_generator(),
        media_type="text/event-stream",
        headers={
            "Cache-Control": "no-cache",
            "Connection": "keep-alive",
        },
    )