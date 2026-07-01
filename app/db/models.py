"""ORM-модели (SQLAlchemy 2.0, typed).

Все доменные данные изолированы по `user_id`: каждая строка принадлежит пользователю,
и репозитории обязаны фильтровать по нему.
"""

from __future__ import annotations

from datetime import date as date_, datetime

from sqlalchemy import DateTime, Float, Index, String, func
from sqlalchemy.orm import DeclarativeBase, Mapped, mapped_column


class Base(DeclarativeBase):
    pass


class Expense(Base):
    __tablename__ = "expenses"

    id: Mapped[int] = mapped_column(primary_key=True)
    user_id: Mapped[str] = mapped_column(String, index=True)  # владелец записи
    amount: Mapped[float] = mapped_column(Float)  # рубли
    category: Mapped[str] = mapped_column(String, index=True)  # trim + lower
    date: Mapped[date_] = mapped_column(index=True)  # дата расхода
    note: Mapped[str | None] = mapped_column(String, nullable=True)
    created_at: Mapped[datetime] = mapped_column(DateTime, server_default=func.now())

    # Частый запрос: траты пользователя за период.
    __table_args__ = (Index("ix_exp_user_date", "user_id", "date"),)


class Budget(Base):
    __tablename__ = "budgets"

    # Один бюджет на пару (пользователь, категория).
    user_id: Mapped[str] = mapped_column(String, primary_key=True)
    category: Mapped[str] = mapped_column(String, primary_key=True)
    monthly_limit: Mapped[float] = mapped_column(Float)
    updated_at: Mapped[datetime] = mapped_column(
        DateTime, server_default=func.now(), onupdate=func.now()
    )
