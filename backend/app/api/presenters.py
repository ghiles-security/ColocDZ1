"""Assemble les réponses qui combinent plusieurs entités."""

from collections.abc import Iterable

from app.schemas.expense import ExpenseOut
from app.schemas.group import (
    BalanceOut,
    DebtSummaryOut,
    GroupDetailOut,
    GroupOut,
    MemberOut,
    TransferOut,
)
from app.schemas.settlement import SettlementOut
from app.services.debt_simplifier import Transfer
from app.services.group_service import GroupDetail


def present_group_detail(detail: GroupDetail) -> GroupDetailOut:
    finances = detail.finances
    names = {member.user_id: member.full_name for member in detail.members}

    def present_transfers(transfers: Iterable[Transfer]) -> list[TransferOut]:
        return [
            TransferOut(
                from_user_id=t.from_user_id,
                from_user_full_name=names[t.from_user_id],
                to_user_id=t.to_user_id,
                to_user_full_name=names[t.to_user_id],
                amount_dzd_centimes=t.amount,
                proposable_dzd_centimes=min(
                    t.amount,
                    finances.max_amount(t.from_user_id, t.to_user_id, include_pending=True),
                ),
            )
            for t in transfers
        ]

    balances = []
    for member in detail.members:
        balance = finances.balances[member.user_id]
        balances.append(
            BalanceOut(
                user_id=member.user_id,
                full_name=member.full_name,
                email=member.email,
                total_paid_centimes=balance.total_paid,
                total_share_centimes=balance.total_share,
                settlements_paid_centimes=balance.settlements_paid,
                settlements_received_centimes=balance.settlements_received,
                net_balance_centimes=balance.net,
            )
        )

    before = present_transfers(finances.direct_debts)
    after = present_transfers(finances.plan.transfers)
    return GroupDetailOut(
        group=GroupOut.model_validate(detail.group),
        members=[MemberOut.model_validate(m) for m in detail.members],
        expenses=[ExpenseOut.model_validate(e) for e in detail.expenses],
        settlements=[SettlementOut.model_validate(s) for s in detail.settlements],
        debt_summary=DebtSummaryOut(
            balances=balances,
            direct_debts_before=before,
            simplified_transfers=after,
            transactions_before_count=len(before),
            transactions_after_count=len(after),
            transactions_saved=max(0, len(before) - len(after)),
            is_optimal=finances.plan.is_optimal,
        ),
    )
