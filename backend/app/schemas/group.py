from datetime import datetime
from typing import Annotated

from pydantic import Field

from app.models.enums import GroupCategory, MemberRole
from app.schemas.auth import Email
from app.schemas.base import ApiModel, RequestModel, Text
from app.schemas.expense import ExpenseOut
from app.schemas.settlement import SettlementOut


class GroupIn(RequestModel):
    name: Annotated[Text, Field(min_length=2, max_length=100)]
    description: Annotated[Text, Field(max_length=300)] = ""
    category: GroupCategory = GroupCategory.COLOCATION
    member_emails: list[Email] = Field(default_factory=list, max_length=50)


class MemberIn(RequestModel):
    email: Email


class GroupOut(ApiModel):
    id: int
    name: str
    description: str
    category: GroupCategory
    base_currency: str
    created_by: int
    created_at: datetime


class GroupSummaryOut(GroupOut):
    member_count: int
    expense_count: int
    total_dzd_centimes: int


class MemberOut(ApiModel):
    id: int
    group_id: int
    user_id: int
    role: MemberRole
    joined_at: datetime
    full_name: str
    email: str


class BalanceOut(ApiModel):
    user_id: int
    full_name: str
    email: str
    total_paid_centimes: int
    total_share_centimes: int
    settlements_paid_centimes: int
    settlements_received_centimes: int
    net_balance_centimes: int


class TransferOut(ApiModel):
    from_user_id: int
    from_user_full_name: str
    to_user_id: int
    to_user_full_name: str
    amount_dzd_centimes: int
    # Part du virement qui n'est pas déjà couverte par un règlement en attente.
    proposable_dzd_centimes: int


class DebtSummaryOut(ApiModel):
    balances: list[BalanceOut]
    direct_debts_before: list[TransferOut]
    simplified_transfers: list[TransferOut]
    transactions_before_count: int
    transactions_after_count: int
    transactions_saved: int
    is_optimal: bool


class GroupCreatedOut(ApiModel):
    group: GroupOut


class GroupsOut(ApiModel):
    groups: list[GroupSummaryOut]


class MembersOut(ApiModel):
    members: list[MemberOut]


class GroupDetailOut(ApiModel):
    group: GroupOut
    members: list[MemberOut]
    expenses: list[ExpenseOut]
    settlements: list[SettlementOut]
    debt_summary: DebtSummaryOut
