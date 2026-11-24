from datetime import date, datetime, timedelta, timezone
from typing import Any

from sqlalchemy import func, case
from sqlalchemy.orm import Session

from backend.services.dtos import (
    ChurnRiskResponse,
    ChurnSignal,
    AtRiskAccountResponse,
)
from db_scripts.tables import (
    Account,
    Ticket,
    UsageEvent,
    Subscription,
    Invoice,
    BillingEvent,
)
from logger import logging


# ──────────────────────────────────────────────
#  Signal weights (must sum to 1.0)
# ──────────────────────────────────────────────
WEIGHT_SUPPORT   = 0.25
WEIGHT_USAGE     = 0.25
WEIGHT_BILLING   = 0.25
WEIGHT_RENEWAL   = 0.25


def _clamp(value: int, lo: int = 0, hi: int = 100) -> int:
    """Clamp an integer to [lo, hi]."""
    return max(lo, min(hi, value))


# ──────────────────────────────────────────────
#  Individual signal scorers
# ──────────────────────────────────────────────

def _score_support_pressure(account_id: str, db: Session) -> ChurnSignal:
    """
    Scores support health (100 = healthy, 0 = critical).

    Penalties:
      - Each open ticket: -8
      - Each critical-priority open ticket: -12 extra
      - Each high-priority open ticket: -6 extra
      - Avg resolution time > 7 days: -15
    """
    score = 100
    details: dict[str, Any] = {}

    # Open ticket counts by priority
    open_tickets = (
        db.query(
            Ticket.priority,
            func.count(Ticket.ticket_id).label("cnt"),
        )
        .filter(
            Ticket.account_id == account_id,
            Ticket.status.ilike("open"),
        )
        .group_by(Ticket.priority)
        .all()
    )

    total_open = 0
    critical_open = 0
    high_open = 0

    for row in open_tickets:
        cnt = row.cnt
        total_open += cnt
        if row.priority and row.priority.lower() == "critical":
            critical_open = cnt
        elif row.priority and row.priority.lower() == "high":
            high_open = cnt

    score -= total_open * 8
    score -= critical_open * 12
    score -= high_open * 6

    details["open_tickets"] = total_open
    details["critical_open"] = critical_open
    details["high_open"] = high_open

    # Average resolution time (for resolved tickets)
    avg_resolution = (
        db.query(
            func.avg(
                func.extract("epoch", Ticket.resolved_at)
                - func.extract("epoch", Ticket.created_at)
            )
        )
        .filter(
            Ticket.account_id == account_id,
            Ticket.resolved_at.isnot(None),
        )
        .scalar()
    )

    if avg_resolution is not None:
        avg_days = avg_resolution / 86400  # seconds → days
        details["avg_resolution_days"] = round(avg_days, 1)
        if avg_days > 7:
            score -= 15
    else:
        details["avg_resolution_days"] = None

    return ChurnSignal(
        name="support_pressure",
        score=_clamp(score),
        weight=WEIGHT_SUPPORT,
        details=details,
    )


def _score_usage_trend(account_id: str, db: Session) -> ChurnSignal:
    """
    Scores product engagement (100 = healthy, 0 = critical).

    Compares event count in the last 30 days vs the previous 30 days.
    A decline triggers penalties; zero usage is critical.
    """
    # now = datetime.now(timezone.utc)
    now = datetime(2026, 5, 31, 22, 30, 0, tzinfo=timezone.utc)
    d30 = now - timedelta(days=30)
    d60 = now - timedelta(days=60)

    recent_count = (
        db.query(func.count(UsageEvent.event_id))
        .filter(
            UsageEvent.account_id == account_id,
            UsageEvent.timestamp >= d30,
        )
        .scalar()
    ) or 0

    previous_count = (
        db.query(func.count(UsageEvent.event_id))
        .filter(
            UsageEvent.account_id == account_id,
            UsageEvent.timestamp >= d60,
            UsageEvent.timestamp < d30,
        )
        .scalar()
    ) or 0

    details: dict[str, Any] = {
        "events_last_30d": recent_count,
        "events_prev_30d": previous_count,
    }

    if previous_count == 0 and recent_count == 0:
        # No usage data at all
        score = 30  # Concerning but not catastrophic — might just be missing data
        details["trend"] = "no_data"
    elif previous_count == 0:
        score = 90  # New customer ramping up
        details["trend"] = "new_activity"
    else:
        change_pct = ((recent_count - previous_count) / previous_count) * 100
        details["change_pct"] = round(change_pct, 1)

        if change_pct >= 10:
            score = 100
            details["trend"] = "growing"
        elif change_pct >= -10:
            score = 80
            details["trend"] = "stable"
        elif change_pct >= -30:
            score = 55
            details["trend"] = "declining"
        elif change_pct >= -50:
            score = 30
            details["trend"] = "sharply_declining"
        else:
            score = 10
            details["trend"] = "critical_decline"

    return ChurnSignal(
        name="usage_trend",
        score=_clamp(score),
        weight=WEIGHT_USAGE,
        details=details,
    )


# def _score_billing_health(account_id: str, db: Session) -> ChurnSignal:
#     """
#     Scores billing/payment health (100 = healthy, 0 = critical).

#     Penalties:
#       - Each overdue invoice: -20
#       - Each payment failure event in last 90 days: -15
#     """
#     score = 100
#     details: dict[str, Any] = {}

#     # Overdue invoices
#     today = date.today()
#     overdue_invoices = (
#         db.query(func.count(Invoice.invoice_id))
#         .filter(
#             Invoice.account_id == account_id,
#             Invoice.due_date < today,
#             Invoice.status.ilike("unpaid"),
#         )
#         .scalar()
#     ) or 0

#     total_overdue_amount = (
#         db.query(func.coalesce(func.sum(Invoice.amount), 0))
#         .filter(
#             Invoice.account_id == account_id,
#             Invoice.due_date < today,
#             Invoice.status.ilike("unpaid"),
#         )
#         .scalar()
#     ) or 0

#     score -= overdue_invoices * 20
#     details["overdue_invoices"] = overdue_invoices
#     details["total_overdue_amount"] = round(float(total_overdue_amount), 2)

#     # Recent payment failures (billing_events in last 90 days)
#     d90 = datetime.now(timezone.utc) - timedelta(days=90)
#     payment_failures = (
#         db.query(func.count(BillingEvent.event_id))
#         .filter(
#             BillingEvent.account_id == account_id,
#             BillingEvent.event_type.ilike("%fail%"),
#             BillingEvent.created_at >= d90,
#         )
#         .scalar()
#     ) or 0

#     score -= payment_failures * 15
#     details["payment_failures_90d"] = payment_failures

#     return ChurnSignal(
#         name="billing_health",
#         score=_clamp(score),
#         weight=WEIGHT_BILLING,
#         details=details,
#     )

def _score_billing_health(account_id: str, db: Session) -> ChurnSignal:
    """
    Scores billing/payment health (100 = healthy, 0 = critical).

    Penalties:
    - Each overdue invoice: -20
    - Each payment failure event in last 90 days: -15
    """
    score = 100
    details: dict[str, Any] = {}

    # Overdue invoices
    overdue_invoices = (
        db.query(func.count(Invoice.invoice_id))
        .filter(
            Invoice.account_id == account_id,
            Invoice.status.ilike("overdue"),
        )
        .scalar()
    ) or 0

    total_overdue_amount = (
        db.query(func.coalesce(func.sum(Invoice.amount), 0))
        .filter(
            Invoice.account_id == account_id,
            Invoice.status.ilike("overdue"),
        )
        .scalar()
    ) or 0

    score -= overdue_invoices * 20

    details["overdue_invoices"] = overdue_invoices
    details["total_overdue_amount"] = round(float(total_overdue_amount), 2)

    # Recent payment failures (billing_events in last 90 days)
    now = datetime(2026, 5, 31, 22, 30, 0, tzinfo=timezone.utc)
    # d90 = datetime.now(timezone.utc) - timedelta(days=90)
    d90 = now - timedelta(days=90)

    payment_issues = (
        db.query(func.count(BillingEvent.event_id))
        .filter(
            BillingEvent.account_id == account_id,
            BillingEvent.event_type.in_([
                "late_payment",
                "chargeback",
                "invoice_dispute",
            ]),
            BillingEvent.created_at >= d90,
        )
        .scalar()
    ) or 0

    score -= payment_issues * 15

    details["payment_issues_90d"] = payment_issues

    return ChurnSignal(
        name="billing_health",
        score=_clamp(score),
        weight=WEIGHT_BILLING,
        details=details,
    )


# def _score_renewal_proximity(account_id: str, db: Session) -> ChurnSignal:
#     """
#     Scores renewal risk (100 = safe, 0 = critical).

#     Active subscription renewing soon with other risk factors = danger.
#     No active subscription = critical.
#     """
#     score = 100
#     details: dict[str, Any] = {}

#     # Get the most recent active subscription
#     subscription = (
#         db.query(Subscription)
#         .filter(
#             Subscription.account_id == account_id,
#             Subscription.status.ilike("active"),
#         )
#         .order_by(Subscription.renewal_date.desc())
#         .first()
#     )

#     if not subscription:
#         # Fallback: check the account table for renewal_date
#         account = (
#             db.query(Account)
#             .filter(Account.account_id == account_id)
#             .first()
#         )
#         if account and account.renewal_date:
#             days_until = (account.renewal_date - date.today()).days
#             details["days_until_renewal"] = days_until
#             details["source"] = "account_table"
#             details["subscription_status"] = "unknown"
#             if days_until <= 30:
#                 score = 30
#             elif days_until <= 60:
#                 score = 55
#             elif days_until <= 90:
#                 score = 75
#         else:
#             details["days_until_renewal"] = None
#             details["subscription_status"] = "no_active_subscription"
#             score = 20
#     else:
#         days_until = (subscription.renewal_date - date.today()).days
#         details["days_until_renewal"] = days_until
#         details["plan"] = subscription.plan
#         details["contract_value"] = float(subscription.contract_value)
#         details["subscription_status"] = subscription.status

#         if days_until <= 30:
#             score = 35
#         elif days_until <= 60:
#             score = 55
#         elif days_until <= 90:
#             score = 75

#     return ChurnSignal(
#         name="renewal_proximity",
#         score=_clamp(score),
#         weight=WEIGHT_RENEWAL,
#         details=details,
#     )

def _score_renewal_proximity(account_id: str, db: Session) -> ChurnSignal:
    """
    Scores renewal proximity (100 = safe, 0 = critical).

    Scoring:
    - No active subscription: 20
    - Renewal date has passed: 0
    - Renewal within 30 days: 35
    - Renewal within 60 days: 55
    - Renewal within 90 days: 75
    - Renewal beyond 90 days: 100
    """
    score = 100
    details: dict[str, Any] = {}

    # Get the most recent active subscription
    subscription = (
        db.query(Subscription)
        .filter(
            Subscription.account_id == account_id,
            Subscription.status == "active",
        )
        .order_by(Subscription.renewal_date.desc())
        .first()
    )

    if not subscription:
        details["days_until_renewal"] = None
        details["subscription_status"] = "no_active_subscription"
        score = 20

    else:
        now = date(2026, 5, 31)
        days_until = (subscription.renewal_date - now).days
        # days_until = (subscription.renewal_date - date.today()).days

        details["days_until_renewal"] = days_until
        details["plan"] = subscription.plan
        details["contract_value"] = float(subscription.contract_value)
        details["subscription_status"] = subscription.status

        if days_until < 0:
            score = 0
        elif days_until <= 30:
            score = 35
        elif days_until <= 60:
            score = 55
        elif days_until <= 90:
            score = 75
        else:
            score = 100

    return ChurnSignal(
        name="renewal_proximity",
        score=_clamp(score),
        weight=WEIGHT_RENEWAL,
        details=details,
    )


# ──────────────────────────────────────────────
#  Public API
# ──────────────────────────────────────────────

def get_churn_risk(account_id: str, db: Session) -> ChurnRiskResponse:
    """Compute a composite churn risk score for one account."""

    account = (
        db.query(Account)
        .filter(Account.account_id == account_id)
        .first()
    )

    if not account:
        raise ValueError(f"Account {account_id} not found")

    signals = [
        _score_support_pressure(account_id, db),
        _score_usage_trend(account_id, db),
        _score_billing_health(account_id, db),
        _score_renewal_proximity(account_id, db),
    ]

    composite = sum(s.score * s.weight for s in signals)
    composite_score = _clamp(round(composite))

    if composite_score <= 25:
        risk_tier = "critical"
    elif composite_score <= 50:
        risk_tier = "high"
    elif composite_score <= 75:
        risk_tier = "medium"
    else:
        risk_tier = "low"

    return ChurnRiskResponse(
        account_id=account.account_id,
        account_name=account.account_name,
        composite_score=composite_score,
        risk_tier=risk_tier,
        signals=signals,
        renewal_date=account.renewal_date,
        contract_value=float(account.contract_value) if account.contract_value else None,
    )


def get_at_risk_accounts(
    db: Session,
    threshold: int = 50,
    limit: int = 10,
) -> list[AtRiskAccountResponse]:
    """Return accounts with composite churn score ≤ threshold, sorted worst-first."""

    all_accounts = db.query(Account).all()
    results: list[AtRiskAccountResponse] = []

    for account in all_accounts:
        try:
            risk = get_churn_risk(account.account_id, db)
        except Exception as e:
            logging.warning(f"Skipping {account.account_id} in churn scan: {e}")
            continue

        if risk.composite_score <= threshold:
            # Find worst signal
            worst = min(risk.signals, key=lambda s: s.score)
            results.append(
                AtRiskAccountResponse(
                    account_id=risk.account_id,
                    account_name=risk.account_name,
                    composite_score=risk.composite_score,
                    risk_tier=risk.risk_tier,
                    top_risk_signal=worst.name,
                )
            )

    results.sort(key=lambda r: r.composite_score)
    return results[:limit]
