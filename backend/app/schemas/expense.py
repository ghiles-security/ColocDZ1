from datetime import date, datetime
from typing import Annotated

from pydantic import Field

from app.models.enums import Currency, ExpenseCategory, RateSource, SplitMode
from app.schemas.base import ApiModel, DecimalInput, EntityId, RequestModel, Text

MAX_PARTICIPANTS = 100


class ExactShareIn(RequestModel):
    user_id: EntityId
    amount_dzd: DecimalInput


class PercentageShareIn(RequestModel):
    user_id: EntityId
    percentage: DecimalInput


class ExpenseIn(RequestModel):
    description: Annotated[Text, Field(min_length=2, max_length=140)]
    category: ExpenseCategory = ExpenseCategory.AUTRE
    paid_by_user_id: EntityId
    original_currency: Currency = Currency.DZD
    original_amount: DecimalInput
    expense_date: date
    split_mode: SplitMode
    # EQUAL : liste vide = tous les membres du groupe.
    participant_user_ids: list[EntityId] = Field(default_factory=list, max_length=MAX_PARTICIPANTS)
    exact_shares: list[ExactShareIn] = Field(default_factory=list, max_length=MAX_PARTICIPANTS)
    percentage_shares: list[PercentageShareIn] = Field(
        default_factory=list, max_length=MAX_PARTICIPANTS
    )
    # Utilisé seulement si l'API est en panne et qu'aucun taux n'est connu.
    manual_rate: DecimalInput | None = None


class ExpenseShareOut(ApiModel):
    id: int
    expense_id: int
    user_id: int
    user_full_name: str
    share_dzd_centimes: int
    percentage_bps: int | None


class ExpenseOut(ApiModel):
    id: int
    group_id: int
    paid_by_user_id: int
    paid_by_full_name: str
    created_by_user_id: int
    description: str
    category: ExpenseCategory
    original_currency: Currency
    original_amount_centimes: int
    exchange_rate_micros: int
    rate_source: RateSource
    rate_date: date
    amount_dzd_centimes: int
    split_mode: SplitMode
    expense_date: date
    created_at: datetime
    shares: list[ExpenseShareOut]


class ExpenseCreatedOut(ApiModel):
    expense: ExpenseOut


class RateOut(ApiModel):
    base_currency: Currency
    target_currency: str = "DZD"
    rate_micros: int
    rate_date: date
    rate_source: RateSource
    converted_dzd_centimes: int | None = None
