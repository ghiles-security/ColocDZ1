import pytest
from alembic.autogenerate import compare_metadata
from alembic.migration import MigrationContext
from sqlalchemy import select
from sqlalchemy.exc import OperationalError

from app.db.seed import DEMO_PASSWORD, seed_if_empty
from app.db.session import get_db, get_engine
from app.main import app
from app.models import Base, Expense, RateSource


def test_health_and_documentation(client) -> None:
    assert client.get("/health").json() == {"status": "ok", "service": "colocdz-api"}
    assert client.get("/health/ready").status_code == 200
    assert client.get("/docs").status_code == 200
    assert "/api/groups/{group_id}/expenses" in client.get("/api/openapi.json").json()["paths"]


@pytest.mark.parametrize("error", [OperationalError("SELECT 1", {}, Exception("connexion perdue"))])
def test_database_outage_returns_503(client, error) -> None:
    class BrokenSession:
        def execute(self, *_args: object) -> None:
            raise error

    app.dependency_overrides[get_db] = BrokenSession
    response = client.get("/health/ready")
    assert response.status_code == 503
    assert "indisponible" in response.json()["error"]
    assert client.get("/health").status_code == 200


def test_unexpected_errors_do_not_leak_details(client) -> None:
    def broken() -> None:
        raise RuntimeError("détail interne secret")

    app.dependency_overrides[get_db] = broken
    response = client.get("/health/ready")
    assert response.status_code == 500
    assert response.json() == {"error": "Erreur interne du serveur."}


def test_errors_share_one_format(client) -> None:
    broken_json = client.post(
        "/api/auth/login", content="{", headers={"Content-Type": "application/json"}
    )
    assert broken_json.status_code == 400
    for response in (broken_json, client.get("/inconnu"), client.put("/health")):
        assert list(response.json()) == ["error"]


def test_cors_only_allows_the_configured_origin(client) -> None:
    def allowed(origin: str) -> str | None:
        response = client.get("/health", headers={"Origin": origin})
        return response.headers.get("access-control-allow-origin")

    assert allowed("https://colocdz.example") == "https://colocdz.example"
    assert allowed("https://pirate.example") is None


def test_migrations_match_the_models(migrated_database) -> None:
    with get_engine().connect() as connection:
        context = MigrationContext.configure(connection)
        assert compare_metadata(context, Base.metadata) == []


def test_seed_is_realistic_honest_and_repeatable(client, db) -> None:
    assert seed_if_empty(db) is True
    assert seed_if_empty(db) is False

    login = client.post(
        "/api/auth/login", json={"email": "amine@colocdz.dz", "password": DEMO_PASSWORD}
    )
    headers = {"Authorization": f"Bearer {login.json()['token']}"}
    groups = {
        g["name"]: g["id"] for g in client.get("/api/groups", headers=headers).json()["groups"]
    }
    detail = client.get(f"/api/groups/{groups['Coloc Bab Ezzouar F3']}", headers=headers).json()
    nets = {b["fullName"]: b["netBalanceCentimes"] for b in detail["debtSummary"]["balances"]}
    assert nets == {
        "Amine Benali": 2_779_688,
        "Karim Boudiaf": -1_417_709,
        "Sara Mansouri": -753_646,
        "Yasmine Khelifi": -608_333,
    }
    assert detail["debtSummary"]["transactionsAfterCount"] == 3
    sources = set(db.scalars(select(Expense.rate_source)))
    assert sources == {RateSource.NATIVE, RateSource.MANUAL}
