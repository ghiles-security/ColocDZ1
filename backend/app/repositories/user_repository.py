from collections.abc import Collection

from sqlalchemy import or_, select
from sqlalchemy.orm import Session, aliased

from app.models import GroupMember, User


class UserRepository:
    def __init__(self, db: Session) -> None:
        self._db = db

    def find_by_id(self, user_id: int) -> User | None:
        return self._db.get(User, user_id)

    def find_by_email(self, email: str) -> User | None:
        return self._db.scalar(select(User).where(User.email == email.lower()))

    def find_by_emails(self, emails: Collection[str]) -> list[User]:
        return list(self._db.scalars(select(User).where(User.email.in_(emails))))

    def add(self, user: User) -> User:
        self._db.add(user)
        self._db.flush()
        return user

    def search_visible(self, viewer_id: int, query: str, limit: int = 10) -> list[User]:
        """Personnes partageant déjà un groupe avec `viewer_id`, ou email exact.

        On n'expose pas l'annuaire complet : les emails sont des données personnelles.
        """
        mine, theirs = aliased(GroupMember), aliased(GroupMember)
        acquaintances = (
            select(theirs.user_id)
            .join(mine, mine.group_id == theirs.group_id)
            .where(mine.user_id == viewer_id)
        )
        return list(
            self._db.scalars(
                select(User)
                .where(
                    User.id != viewer_id,
                    or_(
                        User.email == query.lower(),
                        User.id.in_(acquaintances)
                        & (
                            User.full_name.icontains(query, autoescape=True)
                            | User.email.icontains(query, autoescape=True)
                        ),
                    ),
                )
                .order_by(User.full_name)
                .limit(limit)
            )
        )
