"""Le vrai client HTTP, face à de fausses réponses réseau."""

from collections.abc import Callable
from datetime import date

import httpx
import pytest

from app.core.errors import RateUnavailableError
from app.models import Currency
from app.services.exchange_rate_service import FrankfurterClient

VALID = '{"date":"2026-12-26","base":"EUR","quote":"DZD","rate":150.02}'


def make_client(handler: Callable[[httpx.Request], httpx.Response]) -> FrankfurterClient:
    return FrankfurterClient("https://rates.example/v2/", httpx.MockTransport(handler))


def test_reads_the_real_response_format() -> None:
    requested: list[str] = []

    def handler(request: httpx.Request) -> httpx.Response:
        requested.append(str(request.url))
        return httpx.Response(200, text=VALID)

    live = make_client(handler).fetch(Currency.EUR)
    assert requested == ["https://rates.example/v2/rate/EUR/DZD"]
    assert live.rate_micros == 150_020_000
    assert live.rate_date == date(2026, 12, 26)


@pytest.mark.parametrize(
    "response",
    [
        httpx.Response(500),
        httpx.Response(404, text="Not found"),
        httpx.Response(200, text="<html>panne</html>"),
        httpx.Response(200, text="[]"),
        httpx.Response(200, text=VALID.replace("150.02", "0")),
        httpx.Response(200, text=VALID.replace("150.02", "-3")),
        httpx.Response(200, text=VALID.replace("150.02", '"abc"')),
        httpx.Response(200, text=VALID.replace("150.02", "NaN")),
        httpx.Response(200, text=VALID.replace("EUR", "USD")),
        httpx.Response(200, text=VALID.replace("2026-12-26", "hier")),
    ],
)
def test_bad_responses_are_reported_as_unavailable(response: httpx.Response) -> None:
    with pytest.raises(RateUnavailableError):
        make_client(lambda _: response).fetch(Currency.EUR)


@pytest.mark.parametrize("error", [httpx.ReadTimeout("lent"), httpx.ConnectError("coupé")])
def test_network_errors_are_reported_as_unavailable(error: httpx.HTTPError) -> None:
    def handler(_: httpx.Request) -> httpx.Response:
        raise error

    with pytest.raises(RateUnavailableError):
        make_client(handler).fetch(Currency.EUR)
