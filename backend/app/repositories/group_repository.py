from collections.abc import Sequence

from sqlalchemy import Row, case, func, select
from sqlalchemy.orm import Session, contains_eager

from app.models import Expense, Group, GroupMember, MemberRole, User


class GroupRepository:
    def __init__(self, db: Session) -> None:
        self._db = db

    def find_by_id(self, group_id: int) -> Group | None:
        return self._db.get(Group, group_id)

    def lock(self, group_id: int) -> Group | None:
        """SELECT ... FOR UPDATE : sérialise les écritures financières d'un même groupe."""
        return self._db.scalar(select(Group).where(Group.id == group_id).with_for_update())

    def find_member(self, group_id: int, user_id: int) -> GroupMember | None:
        return self._db.scalar(
            select(GroupMember).where(
                GroupMember.group_id == group_id, GroupMember.user_id == user_id
            )
        )

    def list_members(self, group_id: int) -> list[GroupMember]:
        """Une seule requête (JOIN users), créateur en premier."""
        return list(
            self._db.scalars(
                select(GroupMember)
                .join(GroupMember.user)
                .options(contains_eager(GroupMember.user))
                .where(GroupMember.group_id == group_id)
                .order_by(
                    case((GroupMember.role == MemberRole.OWNER, 0), else_=1),
                    User.full_name,
                    User.id,
                )
            )
        )

    def list_for_user(self, user_id: int) -> Sequence[Row[tuple[Group, int, int, int]]]:
        """Groupes et leurs totaux en une seule requête (pas de N+1)."""
        member_count = (
            select(func.count())
            .where(GroupMember.group_id == Group.id)
            .correlate(Group)
            .scalar_subquery()
        )
        expense_count = (
            select(func.count())
            .where(Expense.group_id == Group.id)
            .correlate(Group)
            .scalar_subquery()
        )
        total = (
            select(func.coalesce(func.sum(Expense.amount_dzd_centimes), 0))
            .where(Expense.group_id == Group.id)
            .correlate(Group)
            .scalar_subquery()
        )
        membership = select(GroupMember.group_id).where(GroupMember.user_id == user_id)
        return self._db.execute(
            select(Group, member_count, expense_count, total)
            .where(Group.id.in_(membership))
            .order_by(Group.created_at.desc(), Group.id.desc())
        ).all()

    def add(self, group: Group) -> Group:
        self._db.add(group)
        self._db.flush()
        return group

    def add_member(self, member: GroupMember) -> None:
        self._db.add(member)
        self._db.flush()

    def delete(self, entity: Group | GroupMember) -> None:
        self._db.delete(entity)
        self._db.flush()
