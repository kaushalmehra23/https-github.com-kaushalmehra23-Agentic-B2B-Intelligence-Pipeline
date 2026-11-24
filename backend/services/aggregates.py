from datetime import datetime, date
from typing import Any
import logging

from sqlalchemy import func, extract
from sqlalchemy.orm import Session

from db_scripts.tables import (
    Account,
    Ticket,
    Invoice,
)

logger = logging.getLogger(__name__)

def parse_date(date_str: str) -> date | datetime:
    try:
        if "T" in date_str:
            return datetime.fromisoformat(date_str)
        return date.fromisoformat(date_str)
    except ValueError:
        return datetime.strptime(date_str, "%Y-%m-%d")

def run_aggregate(query_type: str, filters: dict | None = None, db: Session = None) -> dict:
    if filters is None:
        filters = {}
        
    try:
        if query_type == "total_open_tickets":
            query = db.query(func.count(Ticket.ticket_id)).filter(Ticket.status.ilike("open"))
            
            if "plan" in filters or "industry" in filters:
                query = query.join(Account)
                if "plan" in filters:
                    query = query.filter(Account.plan.ilike(filters["plan"]))
                if "industry" in filters:
                    query = query.filter(Account.industry.ilike(filters["industry"]))
                    
            return {"total_open_tickets": query.scalar() or 0}
            
        elif query_type == "total_arr":
            query = db.query(func.sum(Account.contract_value)).filter(Account.account_status.ilike("active"))
            result = query.scalar() or 0.0
            return {"total_arr": float(result)}
            
        elif query_type == "tickets_by_industry":
            query = (
                db.query(Account.industry, func.count(Ticket.ticket_id))
                .join(Ticket, Account.account_id == Ticket.account_id)
                .group_by(Account.industry)
            )
            return {"tickets_by_industry": [{"industry": row[0], "count": row[1]} for row in query.all()]}
            
        elif query_type == "customers_by_industry":
            query = db.query(Account.industry, func.count(Account.account_id)).group_by(Account.industry)
            return {"customers_by_industry": [{"industry": row[0], "count": row[1]} for row in query.all()]}
            
        elif query_type == "tickets_by_date_range":
            query = db.query(func.count(Ticket.ticket_id))
            if "start_date" in filters and "end_date" in filters:
                query = query.filter(Ticket.created_at >= parse_date(filters["start_date"]))
                query = query.filter(Ticket.created_at <= parse_date(filters["end_date"]))
            if "priority" in filters:
                query = query.filter(Ticket.priority.ilike(filters["priority"]))
            if "status" in filters:
                query = query.filter(Ticket.status.ilike(filters["status"]))
                
            return {"tickets_by_date_range": query.scalar() or 0}
            
        elif query_type == "renewals_in_range":
            query = db.query(Account.account_id, Account.account_name, Account.renewal_date, Account.contract_value, Account.plan)
            if "start_date" in filters and "end_date" in filters:
                query = query.filter(Account.renewal_date >= parse_date(filters["start_date"]).date() if isinstance(parse_date(filters["start_date"]), datetime) else parse_date(filters["start_date"]))
                query = query.filter(Account.renewal_date <= parse_date(filters["end_date"]).date() if isinstance(parse_date(filters["end_date"]), datetime) else parse_date(filters["end_date"]))
                
            results = []
            for row in query.all():
                results.append({
                    "account_id": row.account_id,
                    "account_name": row.account_name,
                    "renewal_date": row.renewal_date.isoformat() if row.renewal_date else None,
                    "contract_value": float(row.contract_value) if row.contract_value else 0.0,
                    "plan": row.plan
                })
            return {"renewals_in_range": results}
            
        elif query_type == "avg_resolution_time":
            query = db.query(
                func.avg(
                    func.extract("epoch", Ticket.resolved_at) - func.extract("epoch", Ticket.created_at)
                )
            ).filter(Ticket.resolved_at.isnot(None))
            
            if "priority" in filters:
                query = query.filter(Ticket.priority.ilike(filters["priority"]))
            if "start_date" in filters and "end_date" in filters:
                query = query.filter(Ticket.created_at >= parse_date(filters["start_date"]))
                query = query.filter(Ticket.created_at <= parse_date(filters["end_date"]))
                
            avg_seconds = query.scalar()
            avg_hours = float(avg_seconds) / 3600.0 if avg_seconds else None
            return {"avg_resolution_time_hours": avg_hours}
            
        elif query_type == "invoiced_amount_by_period":
            query = db.query(func.sum(Invoice.amount))
            if "start_date" in filters and "end_date" in filters:
                start = parse_date(filters["start_date"])
                end = parse_date(filters["end_date"])
                start_d = start.date() if isinstance(start, datetime) else start
                end_d = end.date() if isinstance(end, datetime) else end
                
                query = query.filter(Invoice.due_date >= start_d)
                query = query.filter(Invoice.due_date <= end_d)
                
            return {"invoiced_amount_by_period": float(query.scalar() or 0.0)}
            
        elif query_type in ["avg_health_by_plan", "account_stats_by_plan"]:
            query = db.query(
                Account.plan,
                func.count(Account.account_id),
                func.avg(Account.contract_value)
            ).group_by(Account.plan)
            
            results = []
            for row in query.all():
                results.append({
                    "plan": row[0],
                    "account_count": row[1],
                    "avg_contract_value": float(row[2]) if row[2] else 0.0
                })
            return {"account_stats_by_plan": results}
            
        else:
            raise ValueError(f"Unsupported query_type: {query_type}")
            
    except Exception as e:
        logger.error(f"Error running aggregate query '{query_type}': {e}")
        raise
