from sqlalchemy import exists, or_, select
from sqlalchemy.orm import Session, joinedload, selectinload

from app.models import Expense, ExpenseShare


class ExpenseRepository:
    def __init__(self, db: Session) -> None:
        self._db = db

    def list_by_group(self, group_id: int) -> list[Expense]:
        """Deux requêtes quel que soit le nombre de dépenses : évite le problème N+1."""
        return list(
            self._db.scalars(
                select(Expense)
                .options(
                    joinedload(Expense.payer),
                    selectinload(Expense.shares).joinedload(ExpenseShare.user),
                )
                .where(Expense.group_id == group_id)
                .order_by(Expense.expense_date.desc(), Expense.id.desc())
            )
        )

    def find_in_group(self, group_id: int, expense_id: int) -> Expense | None:
        return self._db.scalar(
            select(Expense).where(Expense.id == expense_id, Expense.group_id == group_id)
        )

    def add(self, expense: Expense) -> Expense:
        """La dépense et ses parts sont insérées dans la même transaction."""
        self._db.add(expense)
        self._db.flush()
        return expense

    def replace_shares(self, expense: Expense, shares: list[ExpenseShare]) -> Expense:
        """Remplace les parts existantes d'une dépense dans la même transaction."""
        expense.shares.clear()
        self._db.flush()
        expense.shares.extend(shares)
        self._db.flush()
        return expense

    def delete(self, expense: Expense) -> None:
        self._db.delete(expense)
        self._db.flush()

    def user_is_involved(self, group_id: int, user_id: int) -> bool:
        has_share = exists().where(
            ExpenseShare.expense_id == Expense.id, ExpenseShare.user_id == user_id
        )
        query = select(
            exists().where(
                Expense.group_id == group_id, or_(Expense.paid_by_user_id == user_id, has_share)
            )
        )
        return bool(self._db.scalar(query))
