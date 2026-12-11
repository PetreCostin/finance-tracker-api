import datetime as dt

from fastapi import APIRouter, HTTPException, Query, Response, status
from sqlalchemy import select

from app.auth import CurrentUser, DbSession
from app.models import Transaction, TransactionType, User
from app.money import to_cents
from app.schemas import TransactionCreate, TransactionOut, TransactionUpdate

router = APIRouter(prefix="/transactions", tags=["transactions"])


def _get_owned(db: DbSession, user: User, tx_id: int) -> Transaction:
    tx = db.get(Transaction, tx_id)
    # Return 404 (not 403) for other users' data so IDs can't be probed.
    if tx is None or tx.owner_id != user.id:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "Transaction not found")
    return tx


@router.get("", response_model=list[TransactionOut])
def list_transactions(
    db: DbSession,
    user: CurrentUser,
    tx_type: TransactionType | None = Query(None, alias="type"),
    category: str | None = None,
    date_from: dt.date | None = None,
    date_to: dt.date | None = None,
    limit: int = Query(50, ge=1, le=200),
    offset: int = Query(0, ge=0),
) -> list[TransactionOut]:
    stmt = select(Transaction).where(Transaction.owner_id == user.id)
    if tx_type is not None:
        stmt = stmt.where(Transaction.type == tx_type)
    if category:
        stmt = stmt.where(Transaction.category == category.strip().lower())
    if date_from:
        stmt = stmt.where(Transaction.date >= date_from)
    if date_to:
        stmt = stmt.where(Transaction.date <= date_to)

    stmt = stmt.order_by(Transaction.date.desc(), Transaction.id.desc())
    stmt = stmt.limit(limit).offset(offset)
    return [TransactionOut.from_model(tx) for tx in db.scalars(stmt)]


@router.post("", response_model=TransactionOut, status_code=status.HTTP_201_CREATED)
def create_transaction(
    payload: TransactionCreate, db: DbSession, user: CurrentUser
) -> TransactionOut:
    tx = Transaction(
        owner_id=user.id,
        type=payload.type,
        amount_cents=to_cents(payload.amount),
        category=payload.category,
        description=payload.description,
        date=payload.date,
    )
    db.add(tx)
    db.commit()
    db.refresh(tx)
    return TransactionOut.from_model(tx)


@router.get("/{tx_id}", response_model=TransactionOut)
def get_transaction(tx_id: int, db: DbSession, user: CurrentUser) -> TransactionOut:
    return TransactionOut.from_model(_get_owned(db, user, tx_id))


@router.patch("/{tx_id}", response_model=TransactionOut)
def update_transaction(
    tx_id: int, payload: TransactionUpdate, db: DbSession, user: CurrentUser
) -> TransactionOut:
    tx = _get_owned(db, user, tx_id)
    changes = payload.model_dump(exclude_unset=True, exclude_none=True)
    if "amount" in changes:
        tx.amount_cents = to_cents(changes.pop("amount"))
    for field, value in changes.items():
        setattr(tx, field, value)
    db.commit()
    db.refresh(tx)
    return TransactionOut.from_model(tx)


@router.delete("/{tx_id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_transaction(tx_id: int, db: DbSession, user: CurrentUser) -> Response:
    tx = _get_owned(db, user, tx_id)
    db.delete(tx)
    db.commit()
    return Response(status_code=status.HTTP_204_NO_CONTENT)
