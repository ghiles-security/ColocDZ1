"""Dépendances FastAPI : session, utilisateur courant et services."""

from typing import Annotated

from fastapi import Depends, Path
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer
from sqlalchemy.orm import Session

from app.core.errors import AuthenticationError
from app.core.security import decode_access_token
from app.db.session import get_db
from app.models import User
from app.schemas.base import MAX_DB_INTEGER
from app.services.auth_service import AuthService
from app.services.exchange_rate_service import ExchangeRateService, RateClient, get_rate_client
from app.services.expense_service import ExpenseService
from app.services.group_service import GroupService
from app.services.login_limiter import login_limiter
from app.services.settlement_service import SettlementService

DbSession = Annotated[Session, Depends(get_db)]
PathId = Annotated[int, Path(ge=1, le=MAX_DB_INTEGER)]

_bearer = HTTPBearer(auto_error=False, description="Token renvoyé par /api/auth/login")


def get_auth_service(db: DbSession) -> AuthService:
    return AuthService(db, login_limiter)


def get_group_service(db: DbSession) -> GroupService:
    return GroupService(db)


def get_rate_service(
    db: DbSession, client: Annotated[RateClient, Depends(get_rate_client)]
) -> ExchangeRateService:
    return ExchangeRateService(db, client)


RateServiceDep = Annotated[ExchangeRateService, Depends(get_rate_service)]


def get_expense_service(db: DbSession, rates: RateServiceDep) -> ExpenseService:
    return ExpenseService(db, rates)


def get_settlement_service(db: DbSession) -> SettlementService:
    return SettlementService(db)


AuthServiceDep = Annotated[AuthService, Depends(get_auth_service)]
GroupServiceDep = Annotated[GroupService, Depends(get_group_service)]
ExpenseServiceDep = Annotated[ExpenseService, Depends(get_expense_service)]
SettlementServiceDep = Annotated[SettlementService, Depends(get_settlement_service)]


def get_current_user(
    credentials: Annotated[HTTPAuthorizationCredentials | None, Depends(_bearer)],
    auth: AuthServiceDep,
) -> User:
    if credentials is None:
        raise AuthenticationError("Authentification requise. Veuillez vous connecter.")
    return auth.get_user(decode_access_token(credentials.credentials))


CurrentUser = Annotated[User, Depends(get_current_user)]
