from collections.abc import Iterable, Sequence
from dataclasses import dataclass

from sqlalchemy.orm import Session

from app.core.errors import ConflictError, NotFoundError, PermissionDeniedError
from app.models import (
    Expense,
    Group,
    GroupCategory,
    GroupMember,
    MemberRole,
    Settlement,
    SettlementStatus,
)
from app.repositories.expense_repository import ExpenseRepository
from app.repositories.group_repository import GroupRepository
from app.repositories.settlement_repository import SettlementRepository
from app.repositories.user_repository import UserRepository
from app.services.debt_simplifier import (
    ExpenseEntry,
    MemberBalance,
    SimplifiedPlan,
    Transfer,
    compute_balances,
    compute_direct_debts,
    simplify_debts,
)
from app.services.settlement_rules import max_settlement_amount


@dataclass(frozen=True)
class GroupFinances:
    """Situation financière d'un groupe, déduite des dépenses et des règlements."""

    balances: dict[int, MemberBalance]
    pending: list[Transfer]
    direct_debts: list[Transfer]
    plan: SimplifiedPlan

    def max_amount(self, from_user_id: int, to_user_id: int, include_pending: bool) -> int:
        paying = sum(t.amount for t in self.pending if t.from_user_id == from_user_id)
        receiving = sum(t.amount for t in self.pending if t.to_user_id == to_user_id)
        return max_settlement_amount(
            self.balances[from_user_id].net,
            self.balances[to_user_id].net,
            paying if include_pending else 0,
            receiving if include_pending else 0,
        )


@dataclass(frozen=True)
class GroupDetail:
    group: Group
    members: list[GroupMember]
    expenses: list[Expense]
    settlements: list[Settlement]
    finances: GroupFinances


def build_finances(
    members: Iterable[GroupMember],
    expenses: Iterable[Expense],
    settlements: Iterable[Settlement],
) -> GroupFinances:
    """Traduit les entités ORM en données simples pour les algorithmes purs."""
    entries = [
        ExpenseEntry(
            e.paid_by_user_id,
            e.amount_dzd_centimes,
            [(s.user_id, s.share_dzd_centimes) for s in e.shares],
        )
        for e in expenses
    ]
    by_status: dict[SettlementStatus, list[Transfer]] = {status: [] for status in SettlementStatus}
    for s in settlements:
        by_status[s.status].append(Transfer(s.from_user_id, s.to_user_id, s.amount_dzd_centimes))
    confirmed = by_status[SettlementStatus.CONFIRME]

    balances = compute_balances((m.user_id for m in members), entries, confirmed)
    return GroupFinances(
        balances=balances,
        pending=by_status[SettlementStatus.PROPOSE],
        direct_debts=compute_direct_debts(entries, confirmed),
        plan=simplify_debts({user_id: b.net for user_id, b in balances.items()}),
    )


class GroupService:
    def __init__(self, db: Session) -> None:
        self._db = db
        self._users = UserRepository(db)
        self._groups = GroupRepository(db)
        self._expenses = ExpenseRepository(db)
        self._settlements = SettlementRepository(db)

    # --- Contrôle d'accès, partagé avec les services de dépenses et de règlements ---

    def require_member(
        self, group_id: int, user_id: int, lock: bool = False
    ) -> tuple[Group, GroupMember]:
        """404 si le groupe n'existe pas, 403 si l'utilisateur n'en est pas membre.

        `lock=True` verrouille le groupe jusqu'à la fin de la transaction.
        """
        group = self._groups.lock(group_id) if lock else self._groups.find_by_id(group_id)
        if group is None:
            raise NotFoundError("Groupe introuvable.")
        member = self._groups.find_member(group_id, user_id)
        if member is None:
            raise PermissionDeniedError("Accès refusé : vous n'êtes pas membre de ce groupe.")
        return group, member

    def list_members(self, group_id: int) -> list[GroupMember]:
        return self._groups.list_members(group_id)

    def get_finances(self, group_id: int) -> GroupFinances:
        return build_finances(
            self._groups.list_members(group_id),
            self._expenses.list_by_group(group_id),
            self._settlements.list_by_group(group_id),
        )

    # --- Cas d'utilisation ---

    def list_for_user(self, user_id: int) -> Sequence[tuple[Group, int, int, int]]:
        return [tuple(row) for row in self._groups.list_for_user(user_id)]

    def get_detail(self, group_id: int, user_id: int) -> GroupDetail:
        group, _ = self.require_member(group_id, user_id)
        members = self._groups.list_members(group_id)
        expenses = self._expenses.list_by_group(group_id)
        settlements = self._settlements.list_by_group(group_id)
        return GroupDetail(
            group, members, expenses, settlements, build_finances(members, expenses, settlements)
        )

    def create(
        self,
        owner_id: int,
        name: str,
        description: str,
        category: GroupCategory,
        member_emails: Sequence[str],
    ) -> Group:
        found = self._users.find_by_emails(member_emails)
        unknown = sorted(set(member_emails) - {user.email for user in found})
        if unknown:
            raise NotFoundError(
                f"Utilisateur(s) introuvable(s) : {', '.join(unknown)}. "
                "Ils doivent d'abord créer un compte."
            )
        members = [GroupMember(user_id=owner_id, role=MemberRole.OWNER)]
        members += [
            GroupMember(user_id=user.id, role=MemberRole.MEMBER)
            for user in found
            if user.id != owner_id
        ]
        group = self._groups.add(
            Group(
                name=name,
                description=description,
                category=category,
                created_by=owner_id,
                members=members,
            )
        )
        self._db.commit()
        return group

    def delete(self, group_id: int, user_id: int) -> None:
        group, member = self.require_member(group_id, user_id, lock=True)
        if member.role is not MemberRole.OWNER:
            raise PermissionDeniedError("Seul le créateur du groupe peut le supprimer.")
        self._groups.delete(group)
        self._db.commit()

    def add_member(self, group_id: int, actor_id: int, email: str) -> list[GroupMember]:
        self.require_member(group_id, actor_id, lock=True)
        user = self._users.find_by_email(email)
        if user is None:
            raise NotFoundError(f"Aucun compte trouvé pour {email}.")
        if self._groups.find_member(group_id, user.id):
            raise ConflictError(f"{user.full_name} fait déjà partie de ce groupe.")
        self._groups.add_member(
            GroupMember(group_id=group_id, user_id=user.id, role=MemberRole.MEMBER)
        )
        self._db.commit()
        return self._groups.list_members(group_id)

    def remove_member(self, group_id: int, actor_id: int, target_id: int) -> list[GroupMember]:
        _, actor = self.require_member(group_id, actor_id, lock=True)
        if actor.role is not MemberRole.OWNER and actor_id != target_id:
            raise PermissionDeniedError("Seul le créateur du groupe peut retirer un autre membre.")
        target = self._groups.find_member(group_id, target_id)
        if target is None:
            raise NotFoundError("Ce membre ne fait pas partie du groupe.")
        if target.role is MemberRole.OWNER:
            raise ConflictError("Le créateur du groupe ne peut pas être retiré.")
        if self._expenses.user_is_involved(
            group_id, target_id
        ) or self._settlements.user_is_involved(group_id, target_id):
            raise ConflictError(
                "Impossible de retirer ce membre : il est impliqué dans des dépenses "
                "ou des règlements."
            )
        self._groups.delete(target)
        self._db.commit()
        return self._groups.list_members(group_id)
