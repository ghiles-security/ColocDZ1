from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from app.core.errors import AuthenticationError, ConflictError
from app.core.security import create_access_token, hash_password, verify_password
from app.models import User
from app.repositories.user_repository import UserRepository
from app.services.login_limiter import LoginLimiter

EMAIL_TAKEN = "Un compte existe déjà avec cette adresse email."
BAD_CREDENTIALS = "Email ou mot de passe incorrect."

# Vérifié quand l'email est inconnu : le temps de réponse ne révèle pas les comptes existants.
_DUMMY_HASH = hash_password("mot-de-passe-factice")


class AuthService:
    def __init__(self, db: Session, limiter: LoginLimiter) -> None:
        self._db = db
        self._users = UserRepository(db)
        self._limiter = limiter

    def register(self, full_name: str, email: str, password: str) -> tuple[User, str]:
        if self._users.find_by_email(email):
            raise ConflictError(EMAIL_TAKEN)
        try:
            user = self._users.add(
                User(full_name=full_name, email=email, password_hash=hash_password(password))
            )
            self._db.commit()
        except IntegrityError as exc:
            # Deux inscriptions simultanées : la contrainte UNIQUE tranche.
            self._db.rollback()
            raise ConflictError(EMAIL_TAKEN) from exc
        return user, create_access_token(user.id)

    def login(self, email: str, password: str) -> tuple[User, str]:
        self._limiter.check(email)
        user = self._users.find_by_email(email)
        valid = verify_password(password, user.password_hash if user else _DUMMY_HASH)
        if user is None or not valid:
            self._limiter.record_failure(email)
            raise AuthenticationError(BAD_CREDENTIALS)
        self._limiter.reset(email)
        return user, create_access_token(user.id)

    def get_user(self, user_id: int) -> User:
        user = self._users.find_by_id(user_id)
        if user is None:
            raise AuthenticationError("Ce compte n'existe plus. Veuillez vous reconnecter.")
        return user

    def search_users(self, viewer_id: int, query: str) -> list[User]:
        cleaned = query.strip()
        if len(cleaned) < 2 or "\x00" in cleaned:
            return []
        return self._users.search_visible(viewer_id, cleaned)
