from langchain.tools import tool
from typing import Any
from backend.services import controller
from backend.services import churn as churn_service
from db_scripts.db_connect import SessionLocal
from rag.vector_store.embeddings import EmbeddingManager

@tool
def get_customer_profile(account_id: str)->dict[str, Any]:
    """This tool returns customer data

    Args:
        account_id (str): Unique ID for each customer

    Returns:
        Dict: Details of customers
    """
    db = SessionLocal()
    
    try:
        result = controller.get_profile(customer_id=account_id, db=db)
        return result.model_dump(mode="json")
    finally:
        db.close()

@tool
def get_ticket_data(account_id: str)->dict[str, Any]:
    """This tool returns data of tickets raised by customer

    Args:
        account_id (str): Unique ID for each customer

    Returns:
        Dict: Details of tickets raised
    """
    db = SessionLocal()
    
    try:
        result = controller.get_tickets(customer_id=account_id, db=db)
        return result.model_dump(mode="json")
    finally:
        db.close()


@tool
def semantic_retriever(query: str)->dict[str, Any]:
    """Semantically retrieves tickets relevant to a natural-language query.

    Searches vector embeddings of ticket subjects and descriptions. Returns
    relevant tickets with metadata: ticket_id, account_id, created_at,
    resolved_at, status, priority, subject, and description.

    Args:
        query: Natural-language query describing the issue or information to search for.

    Returns:
        Dictionary containing relevant tickets and their metadata.
    """
    db = SessionLocal()
    
    try:
        embedding_manager= EmbeddingManager()
        result = controller.semantic_retriever(embedding_manager=embedding_manager, query=query, db=db)
        return result.model_dump(mode="json")
    finally:
        db.close()


@tool
def get_churn_risk_score(account_id: str) -> dict[str, Any]:
    """Computes a composite churn risk score for a customer account.

    Analyzes four signals — support ticket pressure, product usage trends,
    billing/payment health, and subscription renewal proximity — to produce
    a weighted 0-100 risk score with signal-level breakdowns.

    Args:
        account_id (str): Unique ID for the customer account

    Returns:
        Dict: Composite score, risk tier (critical/high/medium/low),
              and individual signal scores with details
    """
    db = SessionLocal()

    try:
        result = churn_service.get_churn_risk(account_id=account_id, db=db)
        return result.model_dump(mode="json")
    finally:
        db.close()


@tool
def get_at_risk_accounts(threshold: int = 50, limit: int = 10) -> dict[str, Any]:
    """Returns accounts with the highest churn risk, sorted worst-first.

    Scans all accounts, computes composite churn scores, and returns
    those scoring at or below the threshold.

    Args:
        threshold (int): Maximum composite score to include (default 50).
                         Lower threshold = only the most critical accounts.
        limit (int): Maximum number of accounts to return (default 10).

    Returns:
        Dict: List of at-risk accounts with scores, risk tiers,
              and their top risk signal
    """
    db = SessionLocal()

    try:
        results = churn_service.get_at_risk_accounts(
            db=db, threshold=threshold, limit=limit
        )
        return {"at_risk_accounts": [r.model_dump(mode="json") for r in results]}
    finally:
        db.close()


# def fuzzy_search(task_plan: dict)->dict[str, Any]:
#     """Returns exact company name using fuzzy search

#     Args:
#         query (str): Company name from query

#     Returns:
#         Dict: task_plan updated with account_id
#     """
#     db = SessionLocal()
    
#     try:
#         if task_plan["steps"][0]["step_type"]=="tool":
#             result = controller.fuzzy_match(query=task_plan["steps"][0]["query"], db=db)
#             for step in task_plan["steps"]:
#                 # step["account_id"] = result["account_id"]
#                 step["account_id"] = result.account_id
#         return task_plan
#     finally:
#         db.close()
    

@tool
def get_subscription(account_id: str) -> dict[str, Any]:
    """Returns subscription details for a customer account"""
    db = SessionLocal()
    try:
        result = controller.get_subscription(account_id=account_id, db=db)
        return result.model_dump(mode="json")
    finally:
        db.close()

# @tool
# def get_invoices(account_id: str) -> dict[str, Any]:
#     """Returns all invoices for a customer account"""
#     db = SessionLocal()
#     try:
#         result = controller.get_invoices(account_id=account_id, db=db)
#         return result.model_dump(mode="json")
#     finally:
#         db.close()



@tool
def get_usage_analytics(account_id: str) -> dict[str, Any]:
    """
    Get aggregated product usage analytics for a customer account.

    Returns:
    - overall engagement metrics
    - active days and usage intensity
    - first and last activity
    - days since last activity
    - recent vs previous 30-day activity
    - activity trend
    - event-type breakdown
    - top activities
    - feature adoption
    - monthly activity trend
    - a limited set of recent activity events

    Use this tool when analyzing customer engagement, product adoption,
    usage behavior, or changes in product activity.

    This tool returns aggregated analytics rather than the complete
    raw usage-event history.
    """
    db = SessionLocal()

    try:
        result = controller.get_usage_analytics(
            account_id=account_id,
            db=db,
        )

        return result.model_dump(mode="json")

    finally:
        db.close()


@tool
def get_invoice_analytics(account_id: str) -> dict[str, Any]:
    """
    Get aggregated billing analytics for a customer account.

    Returns:
    - total invoices and total invoiced amount
    - paid and outstanding amounts
    - average invoice amount
    - invoice status breakdown
    - payment rate
    - paid/unpaid invoice counts
    - overdue invoice count and amount
    - largest and smallest invoices
    - latest invoice information

    Use this tool when analyzing customer billing health, payment behavior,
    outstanding balances, overdue payments, or financial activity.

    This tool returns aggregated billing analytics rather than raw invoice
    history unless raw invoices are explicitly needed.
    """
    db = SessionLocal()

    try:
        result = controller.get_invoice_analytics(
            account_id=account_id,
            db=db,
        )

        return result.model_dump(mode="json")

    finally:
        db.close()





@tool
def get_billing_events(account_id: str) -> dict[str, Any]:
    """Returns billing events for a customer account"""
    db = SessionLocal()
    try:
        result = controller.get_billing_events(account_id=account_id, db=db)
        return result.model_dump(mode="json")
    finally:
        db.close()

# @tool
# def get_usage_events(account_id: str) -> dict[str, Any]:
#     """Returns product usage events for a customer account"""
#     db = SessionLocal()
#     try:
#         result = controller.get_usage_events(account_id=account_id, db=db)
#         return result.model_dump(mode="json")
#     finally:
#         db.close()

@tool
def get_emails_history(account_id: str) -> dict[str, Any]:
    """Returns email communication history for a customer account"""
    db = SessionLocal()
    try:
        result = controller.get_emails(account_id=account_id, db=db)
        return result.model_dump(mode="json")
    finally:
        db.close()

@tool
def get_meetings_history(account_id: str) -> dict[str, Any]:
    """Returns meeting records for a customer account"""
    db = SessionLocal()
    try:
        result = controller.get_meetings(account_id=account_id, db=db)
        return result.model_dump(mode="json")
    finally:
        db.close()

@tool
def get_call_transcripts(account_id: str) -> dict[str, Any]:
    """Returns call transcripts for a customer account"""
    db = SessionLocal()
    try:
        result = controller.get_call_transcripts(account_id=account_id, db=db)
        return result.model_dump(mode="json")
    finally:
        db.close()

@tool
def get_csm_notes(account_id: str) -> dict[str, Any]:
    """Returns CSM notes for a customer account"""
    db = SessionLocal()
    try:
        result = controller.get_csm_notes(account_id=account_id, db=db)
        return result.model_dump(mode="json")
    finally:
        db.close()

@tool
def get_ticket_messages(ticket_id: str) -> dict[str, Any]:
    """Returns the message thread for a specific support ticket"""
    db = SessionLocal()
    try:
        result = controller.get_ticket_messages(ticket_id=ticket_id, db=db)
        return result.model_dump(mode="json")
    finally:
        db.close()


@tool
def fuzzy_search(company_name: str) -> dict[str, Any]:
    """Resolves a company name into its exact account ID using fuzzy matching.
    Use this tool FIRST whenever you need to look up a customer by name.
    It returns the matched account_id which you can then pass to other tools
    like get_customer_profile, get_ticket_data, or get_churn_risk_score.
    
    Args:
        company_name (str): The company name to search for (can be approximate)
    
    Returns:
        Dict: account_id, account_name, and similarity_score
    """
    db = SessionLocal()
    
    try:
        result = controller.fuzzy_match(query=company_name, db=db)
        return result.model_dump(mode="json")
    finally:
        db.close()
        
@tool
def run_aggregate_query(query_type: str, filters: dict | None = None) -> dict[str, Any]:
    """Runs a pre-approved aggregate query on the database.
    
    Supported query_types and their optional filters:
    1. total_open_tickets: Returns count of open tickets. Filters: plan (str), industry (str)
    2. total_arr: Returns sum of contract_value for active accounts.
    3. tickets_by_industry: Returns ticket counts grouped by industry.
    4. customers_by_industry: Returns account counts grouped by industry.
    5. tickets_by_date_range: Returns ticket counts in a period. Filters: start_date (YYYY-MM-DD), end_date, priority, status
    6. renewals_in_range: Returns accounts renewing in a period. Filters: start_date, end_date
    7. avg_resolution_time: Returns average resolution time in hours. Filters: priority, start_date, end_date
    8. invoiced_amount_by_period: Returns total invoiced amount in a period. Filters: start_date, end_date
    9. account_stats_by_plan: Returns account count and average contract value grouped by plan.
    
    Args:
        query_type (str): The type of aggregate query to run.
        filters (dict, optional): Optional filters for the query.
        
    Returns:
        Dict: Results of the aggregate query.
    """
    db = SessionLocal()
    
    try:
        from backend.services.aggregates import run_aggregate
        return run_aggregate(query_type=query_type, filters=filters, db=db)
    finally:
        db.close()
    