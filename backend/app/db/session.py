"""Moteur SQLAlchemy et session par requête."""

from collections.abc import Iterator
from functools import lru_cache

from sqlalchemy import Engine, create_engine
from sqlalchemy.orm import Session, sessionmaker

from app.core.config import get_settings


@lru_cache
def get_engine() -> Engine:
    # pool_pre_ping : Neon coupe les connexions inactives, on les teste avant usage.
    # prepare_threshold=None : compatible avec les poolers PgBouncer (Neon, Supabase).
    return create_engine(
        get_settings().database_url,
        pool_pre_ping=True,
        pool_recycle=300,
        connect_args={"connect_timeout": 10, "prepare_threshold": None},
    )


@lru_cache
def get_session_factory() -> sessionmaker[Session]:
    return sessionmaker(bind=get_engine(), expire_on_commit=False)


def get_db() -> Iterator[Session]:
    """Une session par requête. Toute exception annule la transaction en cours."""
    with get_session_factory()() as session:
        yield session
