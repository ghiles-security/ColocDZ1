"""Entités persistées. Tous les montants sont des centimes entiers (BIGINT)."""

from datetime import date, datetime
from enum import StrEnum

from sqlalchemy import (
    BigInteger,
    CheckConstraint,
    Date,
    DateTime,
    Enum,
    ForeignKey,
    Index,
    String,
    UniqueConstraint,
    func,
)
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.models.base import Base
from app.models.enums import (
    Currency,
    ExpenseCategory,
    GroupCategory,
    MemberRole,
    PaymentMethod,
    RateSource,
    SettlementStatus,
    SplitMode,
)


def enum_column(enum_class: type[StrEnum], name: str) -> Enum:
    """Enum stocké en VARCHAR + CHECK : plus simple à faire évoluer qu'un type natif."""
    return Enum(enum_class, name=name, native_enum=False, create_constraint=True, length=20)


class User(Base):
    __tablename__ = "users"

    id: Mapped[int] = mapped_column(primary_key=True)
    full_name: Mapped[str] = mapped_column(String(80))
    email: Mapped[str] = mapped_column(String(120), unique=True)  # toujours en minuscules
    password_hash: Mapped[str] = mapped_column(String(100))
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())

    __table_args__ = (CheckConstraint("email = lower(email)", name="email_lowercase"),)


class Group(Base):
    __tablename__ = "groups"

    id: Mapped[int] = mapped_column(primary_key=True)
    name: Mapped[str] = mapped_column(String(100))
    description: Mapped[str] = mapped_column(String(300), default="")
    category: Mapped[GroupCategory] = mapped_column(enum_column(GroupCategory, "category"))
    base_currency: Mapped[str] = mapped_column(String(3), default="DZD")
    created_by: Mapped[int] = mapped_column(ForeignKey("users.id", ondelete="RESTRICT"), index=True)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())

    members: Mapped[list["GroupMember"]] = relationship(
        back_populates="group", cascade="all, delete-orphan", passive_deletes=True
    )


class GroupMember(Base):
    __tablename__ = "group_members"

    id: Mapped[int] = mapped_column(primary_key=True)
    group_id: Mapped[int] = mapped_column(ForeignKey("groups.id", ondelete="CASCADE"))
    user_id: Mapped[int] = mapped_column(ForeignKey("users.id", ondelete="RESTRICT"), index=True)
    role: Mapped[MemberRole] = mapped_column(enum_column(MemberRole, "role"))
    joined_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())

    group: Mapped[Group] = relationship(back_populates="members")
    user: Mapped[User] = relationship()

    @property
    def full_name(self) -> str:
        return self.user.full_name

    @property
    def email(self) -> str:
        return self.user.email

    # L'index unique (group_id, user_id) sert aussi aux recherches par group_id seul.
    __table_args__ = (UniqueConstraint("group_id", "user_id"),)


class Expense(Base):
    __tablename__ = "expenses"

    id: Mapped[int] = mapped_column(primary_key=True)
    group_id: Mapped[int] = mapped_column(ForeignKey("groups.id", ondelete="CASCADE"))
    paid_by_user_id: Mapped[int] = mapped_column(
        ForeignKey("users.id", ondelete="RESTRICT"), index=True
    )
    created_by_user_id: Mapped[int] = mapped_column(
        ForeignKey("users.id", ondelete="RESTRICT"), index=True
    )
    description: Mapped[str] = mapped_column(String(140))
    category: Mapped[ExpenseCategory] = mapped_column(enum_column(ExpenseCategory, "category"))
    original_currency: Mapped[Currency] = mapped_column(enum_column(Currency, "currency"))
    original_amount_centimes: Mapped[int] = mapped_column(BigInteger)
    exchange_rate_micros: Mapped[int] = mapped_column(BigInteger)
    rate_source: Mapped[RateSource] = mapped_column(enum_column(RateSource, "rate_source"))
    rate_date: Mapped[date] = mapped_column(Date)
    amount_dzd_centimes: Mapped[int] = mapped_column(BigInteger)
    split_mode: Mapped[SplitMode] = mapped_column(enum_column(SplitMode, "split_mode"))
    expense_date: Mapped[date] = mapped_column(Date)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())

    payer: Mapped[User] = relationship(foreign_keys=[paid_by_user_id])
    shares: Mapped[list["ExpenseShare"]] = relationship(
        back_populates="expense",
        cascade="all, delete-orphan",
        passive_deletes=True,
        order_by="ExpenseShare.id",
    )

    @property
    def paid_by_full_name(self) -> str:
        return self.payer.full_name

    __table_args__ = (
        CheckConstraint("original_amount_centimes > 0", name="original_amount_positive"),
        CheckConstraint("exchange_rate_micros > 0", name="rate_positive"),
        CheckConstraint("amount_dzd_centimes > 0", name="amount_positive"),
        Index("ix_expenses_group_date", "group_id", expense_date.desc(), id.desc()),
    )


class ExpenseShare(Base):
    __tablename__ = "expense_shares"

    id: Mapped[int] = mapped_column(primary_key=True)
    expense_id: Mapped[int] = mapped_column(ForeignKey("expenses.id", ondelete="CASCADE"))
    user_id: Mapped[int] = mapped_column(ForeignKey("users.id", ondelete="RESTRICT"), index=True)
    share_dzd_centimes: Mapped[int] = mapped_column(BigInteger)
    percentage_bps: Mapped[int | None]  # 100,00 % = 10 000 points de base

    expense: Mapped[Expense] = relationship(back_populates="shares")
    user: Mapped[User] = relationship()

    @property
    def user_full_name(self) -> str:
        return self.user.full_name

    __table_args__ = (
        UniqueConstraint("expense_id", "user_id"),
        CheckConstraint("share_dzd_centimes >= 0", name="share_not_negative"),
    )


class Settlement(Base):
    __tablename__ = "settlements"

    id: Mapped[int] = mapped_column(primary_key=True)
    group_id: Mapped[int] = mapped_column(ForeignKey("groups.id", ondelete="CASCADE"))
    from_user_id: Mapped[int] = mapped_column(
        ForeignKey("users.id", ondelete="RESTRICT"), index=True
    )
    to_user_id: Mapped[int] = mapped_column(ForeignKey("users.id", ondelete="RESTRICT"), index=True)
    amount_dzd_centimes: Mapped[int] = mapped_column(BigInteger)
    status: Mapped[SettlementStatus] = mapped_column(
        enum_column(SettlementStatus, "status"), default=SettlementStatus.PROPOSE
    )
    method: Mapped[PaymentMethod] = mapped_column(enum_column(PaymentMethod, "method"))
    note: Mapped[str] = mapped_column(String(240), default="")
    proposed_by_user_id: Mapped[int] = mapped_column(
        ForeignKey("users.id", ondelete="RESTRICT"), index=True
    )
    confirmed_by_user_id: Mapped[int | None] = mapped_column(
        ForeignKey("users.id", ondelete="RESTRICT"), index=True
    )
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now(), onupdate=func.now()
    )

    from_user: Mapped[User] = relationship(foreign_keys=[from_user_id])
    to_user: Mapped[User] = relationship(foreign_keys=[to_user_id])

    @property
    def from_user_full_name(self) -> str:
        return self.from_user.full_name

    @property
    def to_user_full_name(self) -> str:
        return self.to_user.full_name

    __table_args__ = (
        CheckConstraint("amount_dzd_centimes > 0", name="amount_positive"),
        CheckConstraint("from_user_id <> to_user_id", name="distinct_users"),
        CheckConstraint(
            "(status = 'CONFIRME') = (confirmed_by_user_id IS NOT NULL)",
            name="confirmer_if_confirmed",
        ),
        Index("ix_settlements_group_created", "group_id", created_at.desc(), id.desc()),
    )


class ExchangeRateCache(Base):
    __tablename__ = "exchange_rate_cache"

    id: Mapped[int] = mapped_column(primary_key=True)
    base_currency: Mapped[Currency] = mapped_column(enum_column(Currency, "currency"), unique=True)
    rate_micros: Mapped[int] = mapped_column(BigInteger)  # taux vers DZD x 1 000 000
    rate_date: Mapped[date] = mapped_column(Date)
    fetched_at: Mapped[datetime] = mapped_column(DateTime(timezone=True))
    expires_at: Mapped[datetime] = mapped_column(DateTime(timezone=True))

    __table_args__ = (CheckConstraint("rate_micros > 0", name="rate_positive"),)
