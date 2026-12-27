from datetime import date, datetime

from sqlalchemy import select
from sqlalchemy.dialects.postgresql import insert
from sqlalchemy.orm import Session

from app.models import Currency, ExchangeRateCache


class ExchangeRateRepository:
    def __init__(self, db: Session) -> None:
        self._db = db

    def find(self, currency: Currency) -> ExchangeRateCache | None:
        return self._db.scalar(
            select(ExchangeRateCache).where(ExchangeRateCache.base_currency == currency)
        )

    def upsert(
        self,
        currency: Currency,
        rate_micros: int,
        rate_date: date,
        fetched_at: datetime,
        expires_at: datetime,
    ) -> None:
        """INSERT ... ON CONFLICT : sûr même si deux requêtes rafraîchissent ensemble."""
        values = {
            "rate_micros": rate_micros,
            "rate_date": rate_date,
            "fetched_at": fetched_at,
            "expires_at": expires_at,
        }
        self._db.execute(
            insert(ExchangeRateCache)
            .values(base_currency=currency, **values)
            .on_conflict_do_update(index_elements=["base_currency"], set_=values)
        )
