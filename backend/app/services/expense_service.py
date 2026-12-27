from sqlalchemy.orm import Session

from app.core.errors import DomainValidationError, NotFoundError, PermissionDeniedError
from app.models import Expense, ExpenseShare, MemberRole, SplitMode
from app.repositories.expense_repository import ExpenseRepository
from app.schemas.expense import ExpenseIn
from app.services.exchange_rate_service import ExchangeRateService
from app.services.group_service import GroupService
from app.services.money import (
    ShareAmount,
    convert_to_dzd,
    parse_centimes,
    split_equal,
    split_exact,
    split_percentage,
)


def compute_shares(data: ExpenseIn, total: int, member_ids: list[int]) -> list[ShareAmount]:
    """Choisit la méthode de partage. Les parts nulles ne sont pas conservées."""
    match data.split_mode:
        case SplitMode.EQUAL:
            shares = split_equal(total, data.participant_user_ids or member_ids)
        case SplitMode.EXACT:
            shares = split_exact(
                total,
                [(s.user_id, parse_centimes(s.amount_dzd, "Part")) for s in data.exact_shares],
            )
        case SplitMode.PERCENTAGE:
            # Deux décimales de pourcentage = points de base : même analyse que les centimes.
            shares = split_percentage(
                total,
                [
                    (s.user_id, parse_centimes(s.percentage, "Pourcentage"))
                    for s in data.percentage_shares
                ],
            )
    if any(share.user_id not in member_ids for share in shares):
        raise DomainValidationError("Tous les participants doivent être membres du groupe.")
    return [share for share in shares if share.share_dzd_centimes > 0]


class ExpenseService:
    def __init__(self, db: Session, rates: ExchangeRateService) -> None:
        self._db = db
        self._groups = GroupService(db)
        self._expenses = ExpenseRepository(db)
        self._rates = rates

    def create(self, group_id: int, actor_id: int, data: ExpenseIn) -> Expense:
        self._groups.require_member(group_id, actor_id)
        original = parse_centimes(data.original_amount)
        if original == 0:
            raise DomainValidationError("Le montant doit être strictement supérieur à 0.")

        # L'appel réseau se fait avant de verrouiller le groupe, jamais pendant.
        rate = self._rates.get_rate(data.original_currency, data.manual_rate)
        total = convert_to_dzd(original, rate.rate_micros)

        self._groups.require_member(group_id, actor_id, lock=True)
        member_ids = [member.user_id for member in self._groups.list_members(group_id)]
        if data.paid_by_user_id not in member_ids:
            raise DomainValidationError("Le payeur doit être membre du groupe.")

        expense = self._expenses.add(
            Expense(
                group_id=group_id,
                paid_by_user_id=data.paid_by_user_id,
                created_by_user_id=actor_id,
                description=data.description,
                category=data.category,
                original_currency=data.original_currency,
                original_amount_centimes=original,
                exchange_rate_micros=rate.rate_micros,
                rate_source=rate.rate_source,
                rate_date=rate.rate_date,
                amount_dzd_centimes=total,
                split_mode=data.split_mode,
                expense_date=data.expense_date,
                shares=[
                    ExpenseShare(
                        user_id=share.user_id,
                        share_dzd_centimes=share.share_dzd_centimes,
                        percentage_bps=share.percentage_bps,
                    )
                    for share in compute_shares(data, total, member_ids)
                ],
            )
        )
        self._db.commit()
        return expense

    def update(self, group_id: int, actor_id: int, expense_id: int, data: ExpenseIn) -> Expense:
        self._groups.require_member(group_id, actor_id)
        existing = self._expenses.find_in_group(group_id, expense_id)
        if existing is None:
            raise NotFoundError("Dépense introuvable dans ce groupe.")

        original = parse_centimes(data.original_amount)
        if original == 0:
            raise DomainValidationError("Le montant doit être strictement supérieur à 0.")

        # On garde le taux d'origine si la devise ne change pas et aucun taux manuel n'est fourni.
        keep_rate = (
            existing.original_currency == data.original_currency and data.manual_rate is None
        )
        fetched_rate = (
            None if keep_rate else self._rates.get_rate(data.original_currency, data.manual_rate)
        )

        _, member = self._groups.require_member(group_id, actor_id, lock=True)
        expense = self._expenses.find_in_group(group_id, expense_id)
        if expense is None:
            raise NotFoundError("Dépense introuvable dans ce groupe.")

        if member.role is not MemberRole.OWNER and actor_id not in (
            expense.created_by_user_id,
            expense.paid_by_user_id,
        ):
            raise PermissionDeniedError(
                "Seul le payeur, l'auteur de la dépense ou le créateur du groupe "
                "peut la modifier."
            )

        member_ids = [m.user_id for m in self._groups.list_members(group_id)]
        if data.paid_by_user_id not in member_ids:
            raise DomainValidationError("Le payeur doit être membre du groupe.")

        if fetched_rate is not None:
            expense.exchange_rate_micros = fetched_rate.rate_micros
            expense.rate_source = fetched_rate.rate_source
            expense.rate_date = fetched_rate.rate_date

        total = convert_to_dzd(original, expense.exchange_rate_micros)

        expense.paid_by_user_id = data.paid_by_user_id
        expense.description = data.description
        expense.category = data.category
        expense.original_currency = data.original_currency
        expense.original_amount_centimes = original
        expense.amount_dzd_centimes = total
        expense.split_mode = data.split_mode
        expense.expense_date = data.expense_date

        new_shares = [
            ExpenseShare(
                user_id=share.user_id,
                share_dzd_centimes=share.share_dzd_centimes,
                percentage_bps=share.percentage_bps,
            )
            for share in compute_shares(data, total, member_ids)
        ]
        self._expenses.replace_shares(expense, new_shares)
        self._db.commit()
        return expense

    def delete(self, group_id: int, actor_id: int, expense_id: int) -> None:
        _, member = self._groups.require_member(group_id, actor_id, lock=True)
        expense = self._expenses.find_in_group(group_id, expense_id)
        if expense is None:
            raise NotFoundError("Dépense introuvable dans ce groupe.")
        if member.role is not MemberRole.OWNER and actor_id not in (
            expense.created_by_user_id,
            expense.paid_by_user_id,
        ):
            raise PermissionDeniedError(
                "Seul le payeur, l'auteur de la dépense ou le créateur du groupe "
                "peut la supprimer."
            )
        self._expenses.delete(expense)
        self._db.commit()
