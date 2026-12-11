"""Pydantic request and response models."""

import datetime as dt
from decimal import Decimal
from typing import Annotated

from pydantic import BaseModel, ConfigDict, EmailStr, Field, field_validator

from app.models import Transaction, TransactionType
from app.money import from_cents

PositiveMoney = Annotated[Decimal, Field(gt=0, max_digits=12, decimal_places=2)]
Category = Annotated[str, Field(min_length=1, max_length=50)]


class UserCreate(BaseModel):
    email: EmailStr
    password: str = Field(min_length=8)

    @field_validator("password")
    @classmethod
    def bcrypt_limit(cls, value: str) -> str:
        if len(value.encode()) > 72:
            raise ValueError("password must be at most 72 bytes")
        return value


class UserOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    email: EmailStr
    created_at: dt.datetime


class Token(BaseModel):
    access_token: str
    token_type: str = "bearer"


def _normalize_category(value: str | None) -> str | None:
    return value.strip().lower() if value is not None else None


class TransactionCreate(BaseModel):
    type: TransactionType
    amount: PositiveMoney
    category: Category
    description: str = Field(default="", max_length=255)
    date: dt.date

    @field_validator("category")
    @classmethod
    def normalize_category(cls, value: str) -> str:
        return _normalize_category(value)


class TransactionUpdate(BaseModel):
    type: TransactionType | None = None
    amount: PositiveMoney | None = None
    category: Category | None = None
    description: str | None = Field(default=None, max_length=255)
    date: dt.date | None = None

    @field_validator("category")
    @classmethod
    def normalize_category(cls, value: str | None) -> str | None:
        return _normalize_category(value)


class TransactionOut(BaseModel):
    id: int
    type: TransactionType
    amount: Decimal
    category: str
    description: str
    date: dt.date

    @classmethod
    def from_model(cls, tx: Transaction) -> "TransactionOut":
        return cls(
            id=tx.id,
            type=tx.type,
            amount=from_cents(tx.amount_cents),
            category=tx.category,
            description=tx.description,
            date=tx.date,
        )


class CategoryTotal(BaseModel):
    category: str
    total: Decimal


class Summary(BaseModel):
    month: str | None
    income: Decimal
    expenses: Decimal
    balance: Decimal
    expenses_by_category: list[CategoryTotal]


class MonthTotal(BaseModel):
    month: int
    income: Decimal
    expenses: Decimal
    balance: Decimal
