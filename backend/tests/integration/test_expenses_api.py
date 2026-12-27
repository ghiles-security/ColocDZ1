from datetime import UTC, datetime, timedelta

import pytest
from sqlalchemy import event, update

from app.db.session import get_engine
from app.models import ExchangeRateCache


def shares_of(response) -> list[int]:  # type: ignore[no-untyped-def]
    assert response.status_code == 201, response.text
    return [s["shareDzdCentimes"] for s in response.json()["expense"]["shares"]]


def test_equal_split_between_three_members(flat) -> None:
    assert shares_of(flat.spend(flat.amine, "10000")) == [333_334, 333_333, 333_333]
    assert sum(flat.nets().values()) == 0


def test_one_centime_expense(flat) -> None:
    """La part nulle n'est pas enregistrée : les autres membres restent libres de partir."""
    assert shares_of(flat.spend(flat.amine, "0.01")) == [1]
    assert set(flat.nets().values()) == {0}


def test_rounded_percentages_are_accepted(flat) -> None:
    percentages = [
        {"userId": actor.id, "percentage": "33.33"} for actor in (flat.amine, flat.sara, flat.karim)
    ]
    response = flat.spend(flat.amine, "1000", splitMode="PERCENTAGE", percentageShares=percentages)
    assert shares_of(response) == [33_334, 33_333, 33_333]


def test_exact_split_must_equal_the_amount(flat) -> None:
    def spend(*amounts: str):  # type: ignore[no-untyped-def]
        people = (flat.amine, flat.sara)
        return flat.spend(
            flat.amine,
            "100",
            splitMode="EXACT",
            exactShares=[
                {"userId": p.id, "amountDzd": a} for p, a in zip(people, amounts, strict=True)
            ],
        )

    assert shares_of(spend("60", "40")) == [6000, 4000]
    assert spend("60", "39.99").status_code == 422


def test_invalid_expenses_change_nothing(flat, register) -> None:
    outsider = register("Bob")
    invalid = [
        {"originalAmount": "0"},
        {"originalAmount": "-5"},
        {"originalAmount": "1.234"},
        {"originalAmount": 12.5},  # un float JSON est refusé
        {"originalAmount": "99999999999999999999"},
        {"description": " "},
        {"originalCurrency": "XXX"},
        {"expenseDate": "2026-02-30"},
        {"paidByUserId": outsider.id},
        {"participantUserIds": [flat.amine.id, outsider.id]},
        {"splitMode": "EXACT"},
        {"splitMode": "PERCENTAGE", "percentageShares": [{"userId": 1, "percentage": "50"}]},
    ]
    for change in invalid:
        response = flat.spend(flat.amine, "100", **change)
        assert response.status_code == 422, (change, response.text)
        assert response.json()["error"]
    assert flat.amine.get(flat.path).json()["expenses"] == []


def test_delete_permissions(flat) -> None:
    created = flat.spend(flat.sara, "300").json()["expense"]
    path = f"{flat.path}/expenses/{created['id']}"
    assert flat.karim.delete(path).status_code == 403
    assert flat.sara.delete(path).status_code == 200
    assert flat.sara.delete(path).status_code == 404
    assert set(flat.nets().values()) == {0}


def test_currency_uses_live_rate_then_postgresql_cache(flat, rates) -> None:
    first = flat.spend(flat.amine, "20", originalCurrency="EUR").json()["expense"]
    second = flat.spend(flat.amine, "10", originalCurrency="EUR").json()["expense"]
    assert (first["amountDzdCentimes"], first["rateSource"]) == (301_000, "FRANKFURTER_LIVE")
    assert (second["amountDzdCentimes"], second["rateSource"]) == (150_500, "FRANKFURTER_CACHE")
    assert first["rateDate"] == "2026-12-07"
    assert rates.calls == ["EUR"]


def test_expired_cache_is_refreshed_or_used_as_declared_fallback(flat, rates, db) -> None:
    flat.spend(flat.amine, "1", originalCurrency="USD")
    db.execute(
        update(ExchangeRateCache).values(expires_at=datetime.now(UTC) - timedelta(minutes=1))
    )
    db.commit()

    rates.available = False
    stale = flat.spend(flat.amine, "1", originalCurrency="USD").json()["expense"]
    assert (stale["rateSource"], stale["rateDate"]) == ("FALLBACK_CACHE", "2026-12-07")

    rates.available, rates.rate_micros = True, 140_000_000
    fresh = flat.spend(flat.amine, "1", originalCurrency="USD").json()["expense"]
    assert (fresh["rateSource"], fresh["amountDzdCentimes"]) == ("FRANKFURTER_LIVE", 14_000)


def test_without_any_known_rate_nothing_is_invented(flat, rates) -> None:
    rates.available = False
    refused = flat.spend(flat.amine, "10", originalCurrency="EUR")
    assert refused.status_code == 503
    assert "manuellement" in refused.json()["error"]

    manual = flat.spend(flat.amine, "10", originalCurrency="EUR", manualRate="150,25")
    expense = manual.json()["expense"]
    assert (expense["rateSource"], expense["amountDzdCentimes"]) == ("MANUAL", 150_250)


def test_manual_rate_never_replaces_an_available_rate(flat) -> None:
    expense = flat.spend(flat.amine, "10", originalCurrency="EUR", manualRate="1").json()["expense"]
    assert expense["rateSource"] == "FRANKFURTER_LIVE"


def test_conversion_preview(flat, rates) -> None:
    body = flat.amine.get("/rates/convert?from=EUR&amount=24").json()
    assert (body["convertedDzdCentimes"], body["rateSource"]) == (361_200, "FRANKFURTER_LIVE")
    assert flat.amine.get("/rates/convert?from=XYZ").status_code == 422
    assert flat.amine.get("/rates/convert?from=EUR&amount=abc").status_code == 422
    native = flat.amine.get("/rates/convert?from=DZD&amount=5").json()
    assert (native["convertedDzdCentimes"], native["rateSource"]) == (500, "NATIVE")
    assert rates.calls == ["EUR"]


@pytest.mark.parametrize("path", ["/groups/{id}", "/groups"])
def test_query_count_does_not_grow_with_data(flat, path) -> None:
    """Garde-fou contre le problème N+1."""

    def count_queries() -> int:
        statements: list[str] = []

        def record(_c, _cur, statement, *_args):  # type: ignore[no-untyped-def]
            statements.append(statement)

        event.listen(get_engine(), "before_cursor_execute", record)
        try:
            assert flat.amine.get(path.format(id=flat.id)).status_code == 200
        finally:
            event.remove(get_engine(), "before_cursor_execute", record)
        return len(statements)

    flat.spend(flat.amine, "300")
    flat.propose(flat.sara, flat.amine, "1")
    baseline = count_queries()
    for _ in range(8):
        flat.spend(flat.sara, "90")
        flat.propose(flat.karim, flat.amine, "1")
    flat.amine.post("/groups", {"name": "Autre groupe"})
    assert count_queries() == baseline


def test_edit_expense_recalculates_shares(flat) -> None:
    created = flat.spend(flat.sara, "300").json()["expense"]
    path = f"{flat.path}/expenses/{created['id']}"
    payload = {
        "description": "Courses modifiées",
        "originalAmount": "600",
        "originalCurrency": "DZD",
        "expenseDate": created["expenseDate"],
        "paidByUserId": flat.sara.id,
        "participantUserIds": [flat.amine.id, flat.sara.id, flat.karim.id],
        "splitMode": "EQUAL",
    }
    response = flat.sara.put(path, json=payload)
    assert response.status_code == 200, response.text
    updated = response.json()["expense"]
    assert updated["description"] == "Courses modifiées"
    assert [s["shareDzdCentimes"] for s in updated["shares"]] == [20_000, 20_000, 20_000]
    assert sum(flat.nets().values()) == 0


def test_edit_expense_permissions_and_not_found(flat) -> None:
    created = flat.spend(flat.sara, "300").json()["expense"]
    path = f"{flat.path}/expenses/{created['id']}"
    payload = {
        "description": "Test droits",
        "originalAmount": "300",
        "originalCurrency": "DZD",
        "expenseDate": created["expenseDate"],
        "paidByUserId": flat.sara.id,
        "participantUserIds": [flat.amine.id, flat.sara.id, flat.karim.id],
        "splitMode": "EQUAL",
    }
    assert flat.karim.put(path, json=payload).status_code == 403
    assert flat.sara.put(f"{flat.path}/expenses/999999", json=payload).status_code == 404
