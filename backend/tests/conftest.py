"""Les tests tournent sur une vraie base PostgreSQL séparée, créée par les migrations."""

import os
from collections.abc import Iterator
from dataclasses import dataclass, field
from datetime import date
from pathlib import Path

import bcrypt
import pytest

TEST_DATABASE_URL = os.environ.get(
    "TEST_DATABASE_URL", "postgresql://colocdz:colocdz@localhost:5432/colocdz_test"
)
if "test" not in TEST_DATABASE_URL.rsplit("/", 1)[-1]:
    raise RuntimeError("TEST_DATABASE_URL doit désigner une base dont le nom contient « test ».")
# À définir avant d'importer l'application, qui lit sa configuration au chargement.
os.environ["DATABASE_URL"] = TEST_DATABASE_URL
os.environ["JWT_SECRET"] = "secret-reserve-aux-tests-0123456789abcdef"
os.environ["ALLOWED_ORIGINS"] = "https://colocdz.example"

from alembic import command
from alembic.config import Config
from fastapi.testclient import TestClient
from sqlalchemy import text
from sqlalchemy.orm import Session

from app.core.errors import RateUnavailableError
from app.db.session import get_engine, get_session_factory
from app.main import app
from app.models import Base, Currency
from app.services.exchange_rate_service import LiveRate, get_rate_client
from app.services.login_limiter import login_limiter


@pytest.fixture(autouse=True)
def fast_bcrypt(monkeypatch: pytest.MonkeyPatch) -> None:
    """Vrai bcrypt, mais au coût minimal : la suite reste rapide."""
    original = bcrypt.gensalt
    monkeypatch.setattr(bcrypt, "gensalt", lambda rounds=4: original(rounds=4))


@pytest.fixture(scope="session")
def migrated_database() -> None:
    config = Config(str(Path(__file__).parent.parent / "alembic.ini"))
    command.downgrade(config, "base")
    command.upgrade(config, "head")


@pytest.fixture
def clean_database(migrated_database: None) -> None:
    tables = ", ".join(table.name for table in Base.metadata.sorted_tables)
    with get_engine().begin() as connection:
        connection.execute(text(f"TRUNCATE {tables} RESTART IDENTITY CASCADE"))
    login_limiter.__init__()


@pytest.fixture
def db(clean_database: None) -> Iterator[Session]:
    with get_session_factory()() as session:
        yield session


@dataclass
class FakeRateClient:
    """Remplace l'API Frankfurter : aucun test ne dépend d'Internet."""

    rate_micros: int = 150_500_000
    available: bool = True
    calls: list[Currency] = field(default_factory=list)

    def fetch(self, currency: Currency) -> LiveRate:
        self.calls.append(currency)
        if not self.available:
            raise RateUnavailableError("panne simulée")
        return LiveRate(self.rate_micros, date(2026, 12, 7))


@pytest.fixture
def rates() -> FakeRateClient:
    return FakeRateClient()


@pytest.fixture
def client(clean_database: None, rates: FakeRateClient) -> Iterator[TestClient]:
    app.dependency_overrides[get_rate_client] = lambda: rates
    with TestClient(app, raise_server_exceptions=False) as test_client:
        yield test_client
    app.dependency_overrides.clear()


@dataclass
class Actor:
    """Un utilisateur connecté, avec des raccourcis pour appeler l'API."""

    http: TestClient
    id: int
    email: str
    token: str

    def request(self, method: str, path: str, json: object = None):  # type: ignore[no-untyped-def]
        headers = {"Authorization": f"Bearer {self.token}"}
        return self.http.request(method, f"/api{path}", json=json, headers=headers)

    def get(self, path: str):  # type: ignore[no-untyped-def]
        return self.request("GET", path)

    def post(self, path: str, json: object):  # type: ignore[no-untyped-def]
        return self.request("POST", path, json)

    def put(self, path: str, json: object):  # type: ignore[no-untyped-def]
        return self.request("PUT", path, json)

    def patch(self, path: str, json: object):  # type: ignore[no-untyped-def]
        return self.request("PATCH", path, json)

    def delete(self, path: str):  # type: ignore[no-untyped-def]
        return self.request("DELETE", path)


@pytest.fixture
def register(client: TestClient):  # type: ignore[no-untyped-def]
    def _register(name: str) -> Actor:
        email = f"{name.lower()}@example.com"
        response = client.post(
            "/api/auth/register",
            json={"fullName": f"{name} Test", "email": email, "password": "Password123!"},
        )
        assert response.status_code == 201, response.text
        body = response.json()
        return Actor(client, body["user"]["id"], email, body["token"])

    return _register


@dataclass
class Flat:
    """Une colocation : Amine (créateur), Sara et Karim."""

    id: int
    amine: Actor
    sara: Actor
    karim: Actor

    @property
    def path(self) -> str:
        return f"/groups/{self.id}"

    def spend(self, payer: Actor, amount: str, **overrides: object):  # type: ignore[no-untyped-def]
        payload: dict[str, object] = {
            "description": "Dépense de test",
            "category": "COURSES",
            "paidByUserId": payer.id,
            "originalCurrency": "DZD",
            "originalAmount": amount,
            "expenseDate": "2026-12-07",
            "splitMode": "EQUAL",
        }
        return payer.post(f"{self.path}/expenses", payload | overrides)

    def propose(self, debtor: Actor, creditor: Actor, amount: str, by: Actor | None = None):  # type: ignore[no-untyped-def]
        return (by or debtor).post(
            f"{self.path}/settlements",
            {"fromUserId": debtor.id, "toUserId": creditor.id, "amountDzd": amount},
        )

    def transition(self, actor: Actor, settlement_id: int, status: str):  # type: ignore[no-untyped-def]
        return actor.patch(
            f"{self.path}/settlements/{settlement_id}/transition", {"status": status}
        )

    def summary(self) -> dict:  # type: ignore[type-arg]
        response = self.amine.get(self.path)
        assert response.status_code == 200, response.text
        return response.json()["debtSummary"]

    def nets(self) -> dict[int, int]:
        return {b["userId"]: b["netBalanceCentimes"] for b in self.summary()["balances"]}


@pytest.fixture
def flat(register) -> Flat:  # type: ignore[no-untyped-def]
    amine, sara, karim = register("Amine"), register("Sara"), register("Karim")
    response = amine.post(
        "/groups", {"name": "Coloc Test", "memberEmails": [sara.email, karim.email]}
    )
    assert response.status_code == 201, response.text
    return Flat(response.json()["group"]["id"], amine, sara, karim)
