import datetime as dt

from fastapi import APIRouter, Query
from sqlalchemy import extract, func, select

from app.auth import CurrentUser, DbSession
from app.models import Transaction, TransactionType
from app.money import from_cents
from app.schemas import CategoryTotal, MonthTotal, Summary

router = APIRouter(prefix="/reports", tags=["reports"])


def _month_bounds(month: str) -> tuple[dt.date, dt.date]:
    year, mon = (int(part) for part in month.split("-"))
    start = dt.date(year, mon, 1)
    end = dt.date(year + 1, 1, 1) if mon == 12 else dt.date(year, mon + 1, 1)
    return start, end


@router.get("/summary", response_model=Summary)
def summary(
    db: DbSession,
    user: CurrentUser,
    month: str | None = Query(None, pattern=r"^\d{4}-(0[1-9]|1[0-2])$"),
) -> Summary:
    """Income, expenses, balance and expenses per category (optionally for one month)."""
    stmt = (
        select(Transaction.type, Transaction.category, func.sum(Transaction.amount_cents))
        .where(Transaction.owner_id == user.id)
        .group_by(Transaction.type, Transaction.category)
    )
    if month:
        start, end = _month_bounds(month)
        stmt = stmt.where(Transaction.date >= start, Transaction.date < end)

    income = expenses = 0
    by_category: dict[str, int] = {}
    for tx_type, category, total in db.execute(stmt):
        if tx_type == TransactionType.INCOME:
            income += total
        else:
            expenses += total
            by_category[category] = by_category.get(category, 0) + total

    ranked = sorted(by_category.items(), key=lambda item: item[1], reverse=True)
    return Summary(
        month=month,
        income=from_cents(income),
        expenses=from_cents(expenses),
        balance=from_cents(income - expenses),
        expenses_by_category=[
            CategoryTotal(category=cat, total=from_cents(cents)) for cat, cents in ranked
        ],
    )


@router.get("/monthly", response_model=list[MonthTotal])
def monthly(
    db: DbSession, user: CurrentUser, year: int = Query(..., ge=2000, le=2100)
) -> list[MonthTotal]:
    """Income and expenses for each of the 12 months of a year."""
    month_col = extract("month", Transaction.date)
    stmt = (
        select(month_col, Transaction.type, func.sum(Transaction.amount_cents))
        .where(
            Transaction.owner_id == user.id,
            Transaction.date >= dt.date(year, 1, 1),
            Transaction.date < dt.date(year + 1, 1, 1),
        )
        .group_by(month_col, Transaction.type)
    )
    totals = {m: {"income": 0, "expenses": 0} for m in range(1, 13)}
    for month, tx_type, total in db.execute(stmt):
        key = "income" if tx_type == TransactionType.INCOME else "expenses"
        totals[int(month)][key] += total

    return [
        MonthTotal(
            month=m,
            income=from_cents(t["income"]),
            expenses=from_cents(t["expenses"]),
            balance=from_cents(t["income"] - t["expenses"]),
        )
        for m, t in totals.items()
    ]
