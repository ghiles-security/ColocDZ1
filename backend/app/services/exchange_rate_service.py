"""Taux de change vers le DZD : API Frankfurter v2, cache PostgreSQL et repli."""

import json
import logging
from collections.abc import Callable
from dataclasses import dataclass
from datetime import UTC, date, datetime, timedelta
from decimal import Decimal
from typing import Protocol

import httpx
from sqlalchemy.orm import Session

from app.core.config import get_settings
from app.core.errors import DomainValidationError, RateUnavailableError
from app.models import Currency, ExchangeRateCache, RateSource
from app.repositories.exchange_rate_repository import ExchangeRateRepository
from app.services.money import RATE_SCALE, parse_rate_micros, rate_to_micros

logger = logging.getLogger(__name__)

CACHE_TTL = timedelta(hours=6)
FETCH_TIMEOUT_SECONDS = 4.0


@dataclass(frozen=True)
class LiveRate:
    rate_micros: int
    rate_date: date


@dataclass(frozen=True)
class RateResult:
    base_currency: Currency
    rate_micros: int
    rate_date: date
    rate_source: RateSource


class RateClient(Protocol):
    def fetch(self, currency: Currency) -> LiveRate: ...


class FrankfurterClient:
    """Lit GET /rate/{devise}/DZD. Toute anomalie devient RateUnavailableError."""

    def __init__(self, base_url: str, transport: httpx.BaseTransport | None = None) -> None:
        self._base_url = base_url.rstrip("/")
        self._transport = transport

    def fetch(self, currency: Currency) -> LiveRate:
        try:
            with httpx.Client(timeout=FETCH_TIMEOUT_SECONDS, transport=self._transport) as client:
                response = client.get(f"{self._base_url}/rate/{currency}/DZD")
                response.raise_for_status()
            # parse_float=Decimal : le taux n'est jamais converti en float.
            payload = json.loads(response.text, parse_float=Decimal)
            if payload["base"] != currency or payload["quote"] != "DZD":
                raise ValueError("paire de devises inattendue")
            return LiveRate(
                rate_micros=rate_to_micros(Decimal(payload["rate"])),
                rate_date=date.fromisoformat(payload["date"]),
            )
        except (
            httpx.HTTPError,
            ArithmeticError,
            KeyError,
            TypeError,
            ValueError,
            DomainValidationError,
        ) as exc:
            logger.warning("Frankfurter indisponible pour %s : %r", currency, exc)
            raise RateUnavailableError("Service de taux de change indisponible.") from exc


def get_rate_client() -> RateClient:
    return FrankfurterClient(get_settings().frankfurter_api_url)


class ExchangeRateService:
    def __init__(
        self,
        db: Session,
        client: RateClient,
        clock: Callable[[], datetime] = lambda: datetime.now(UTC),
    ) -> None:
        self._db = db
        self._repository = ExchangeRateRepository(db)
        self._client = client
        self._clock = clock

    def get_rate(
        self, currency: Currency, manual_rate: str | int | None = None, force_refresh: bool = False
    ) -> RateResult:
        """Ordre : cache frais, API, dernier taux connu, taux saisi, sinon erreur 503.

        Aucun taux n'est inventé : la source et la date réelles sont toujours renvoyées.
        """
        now = self._clock()
        if currency is Currency.DZD:
            return RateResult(currency, RATE_SCALE, now.date(), RateSource.NATIVE)

        cached = self._repository.find(currency)
        # Libère la connexion : aucun verrou ni transaction pendant l'appel réseau.
        self._db.commit()

        if cached and cached.expires_at > now and not force_refresh:
            return self._from_cache(cached, RateSource.FRANKFURTER_CACHE)

        try:
            live = self._client.fetch(currency)
        except RateUnavailableError:
            if cached:
                return self._from_cache(cached, RateSource.FALLBACK_CACHE)
            if manual_rate is not None:
                micros = parse_rate_micros(manual_rate)
                return RateResult(currency, micros, now.date(), RateSource.MANUAL)
            raise RateUnavailableError(
                "Service de taux de change indisponible et aucun taux connu pour "
                f"{currency}. Saisissez le taux manuellement ou réessayez plus tard."
            ) from None

        self._repository.upsert(
            currency, live.rate_micros, live.rate_date, fetched_at=now, expires_at=now + CACHE_TTL
        )
        self._db.commit()
        return RateResult(currency, live.rate_micros, live.rate_date, RateSource.FRANKFURTER_LIVE)

    @staticmethod
    def _from_cache(cached: ExchangeRateCache, source: RateSource) -> RateResult:
        return RateResult(cached.base_currency, cached.rate_micros, cached.rate_date, source)
