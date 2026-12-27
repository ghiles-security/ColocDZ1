from datetime import datetime
from typing import Annotated, Literal

from pydantic import Field

from app.models.enums import PaymentMethod, SettlementStatus
from app.schemas.base import ApiModel, DecimalInput, EntityId, RequestModel, Text


class SettlementIn(RequestModel):
    from_user_id: EntityId
    to_user_id: EntityId
    amount_dzd: DecimalInput
    method: PaymentMethod = PaymentMethod.BARIDIMOB
    note: Annotated[Text, Field(max_length=240)] = ""


class TransitionIn(RequestModel):
    status: Literal[SettlementStatus.CONFIRME, SettlementStatus.ANNULE]


class SettlementOut(ApiModel):
    id: int
    group_id: int
    from_user_id: int
    from_user_full_name: str
    to_user_id: int
    to_user_full_name: str
    amount_dzd_centimes: int
    status: SettlementStatus
    method: PaymentMethod
    note: str
    proposed_by_user_id: int
    confirmed_by_user_id: int | None
    created_at: datetime
    updated_at: datetime


class SettlementResultOut(ApiModel):
    settlement: SettlementOut
