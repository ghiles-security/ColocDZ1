from sqlalchemy import exists, or_, select
from sqlalchemy.orm import Session, joinedload

from app.models import Settlement


class SettlementRepository:
    def __init__(self, db: Session) -> None:
        self._db = db

    def list_by_group(self, group_id: int) -> list[Settlement]:
        return list(
            self._db.scalars(
                select(Settlement)
                .options(joinedload(Settlement.from_user), joinedload(Settlement.to_user))
                .where(Settlement.group_id == group_id)
                .order_by(Settlement.created_at.desc(), Settlement.id.desc())
            )
        )

    def find_in_group(self, group_id: int, settlement_id: int) -> Settlement | None:
        return self._db.scalar(
            select(Settlement).where(
                Settlement.id == settlement_id, Settlement.group_id == group_id
            )
        )

    def add(self, settlement: Settlement) -> Settlement:
        self._db.add(settlement)
        self._db.flush()
        return settlement

    def user_is_involved(self, group_id: int, user_id: int) -> bool:
        query = select(
            exists().where(
                Settlement.group_id == group_id,
                or_(Settlement.from_user_id == user_id, Settlement.to_user_id == user_id),
            )
        )
        return bool(self._db.scalar(query))
