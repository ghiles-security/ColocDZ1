from concurrent.futures import ThreadPoolExecutor
from datetime import UTC, datetime, timedelta

import jwt
import pytest
from sqlalchemy import select

from app.core.config import get_settings
from app.models import User

ACCOUNT = {"fullName": "Alice Test", "email": "Alice@Example.com", "password": "Password123!"}


def test_register_login_and_profile(client, db) -> None:
    created = client.post("/api/auth/register", json=ACCOUNT)
    assert created.status_code == 201
    assert created.json()["user"]["email"] == "alice@example.com"
    assert "password" not in created.text.lower()

    logged = client.post(
        "/api/auth/login", json={"email": "ALICE@example.com", "password": "Password123!"}
    )
    assert logged.status_code == 200
    headers = {"Authorization": f"Bearer {logged.json()['token']}"}
    assert client.get("/api/auth/me", headers=headers).json()["user"]["fullName"] == "Alice Test"

    stored = db.scalar(select(User.password_hash))
    assert stored.startswith("$2b$")


def test_name_is_trimmed_but_password_is_kept_as_typed(client) -> None:
    created = client.post(
        "/api/auth/register", json=ACCOUNT | {"fullName": "  Alice  ", "password": " espace 1 "}
    )
    assert created.json()["user"]["fullName"] == "Alice"
    login = {"email": ACCOUNT["email"]}
    assert client.post("/api/auth/login", json=login | {"password": "espace 1"}).status_code == 401
    accepted = client.post("/api/auth/login", json=login | {"password": " espace 1 "})
    assert accepted.status_code == 200


def test_duplicate_email_is_a_conflict(client) -> None:
    assert client.post("/api/auth/register", json=ACCOUNT).status_code == 201
    duplicate = client.post("/api/auth/register", json=ACCOUNT)
    assert duplicate.status_code == 409
    assert "existe déjà" in duplicate.json()["error"]


def test_simultaneous_registrations_create_one_account(client) -> None:
    with ThreadPoolExecutor(8) as pool:
        codes = list(
            pool.map(
                lambda _: client.post("/api/auth/register", json=ACCOUNT).status_code, range(8)
            )
        )
    assert sorted(codes) == [201] + [409] * 7


@pytest.mark.parametrize(
    "change",
    [
        {"fullName": "A"},
        {"email": "pas-un-email"},
        {"password": "court"},
        {"password": "é" * 40},  # plus de 72 octets
        {"fullName": "Nul\u0000"},
    ],
)
def test_invalid_registration_is_rejected(client, change) -> None:
    response = client.post("/api/auth/register", json=ACCOUNT | change)
    assert response.status_code == 422
    assert response.json()["error"]


def test_wrong_credentials_do_not_reveal_which_part_is_wrong(client) -> None:
    client.post("/api/auth/register", json=ACCOUNT)
    wrong = client.post("/api/auth/login", json={"email": ACCOUNT["email"], "password": "faux"})
    unknown = client.post("/api/auth/login", json={"email": "x@example.com", "password": "faux"})
    assert wrong.status_code == unknown.status_code == 401
    assert wrong.json() == unknown.json()


def test_repeated_failures_are_blocked(client) -> None:
    client.post("/api/auth/register", json=ACCOUNT)
    attempt = {"email": ACCOUNT["email"], "password": "faux"}
    codes = [client.post("/api/auth/login", json=attempt).status_code for _ in range(11)]
    assert codes == [401] * 10 + [429]


@pytest.mark.parametrize(
    ("method", "path"),
    [
        ("GET", "/auth/me"),
        ("GET", "/users/search?q=al"),
        ("GET", "/rates/convert"),
        ("GET", "/groups"),
        ("POST", "/groups"),
        ("GET", "/groups/1"),
        ("DELETE", "/groups/1"),
        ("POST", "/groups/1/members"),
        ("DELETE", "/groups/1/members/1"),
        ("POST", "/groups/1/expenses"),
        ("DELETE", "/groups/1/expenses/1"),
        ("POST", "/groups/1/settlements"),
        ("PATCH", "/groups/1/settlements/1/transition"),
    ],
)
def test_every_private_route_requires_a_token(client, method, path) -> None:
    assert client.request(method, f"/api{path}").status_code == 401


def test_invalid_expired_and_forged_tokens_are_refused(client, register) -> None:
    alice = register("Alice")
    now = datetime.now(UTC)
    claims = {"sub": str(alice.id), "exp": now + timedelta(hours=1)}
    secret = get_settings().jwt_secret
    tokens = [
        "nimporte.quoi.ici",
        jwt.encode(claims | {"exp": now - timedelta(seconds=1)}, secret, "HS256"),
        jwt.encode(claims, "un-autre-secret-de-plus-de-32-caracteres", "HS256"),
        jwt.encode(claims, None, "none"),
        jwt.encode({"sub": str(alice.id)}, secret, "HS256"),
        jwt.encode(claims | {"sub": "999999"}, secret, "HS256"),
    ]
    for token in tokens:
        response = client.get("/api/auth/me", headers={"Authorization": f"Bearer {token}"})
        assert response.status_code == 401, token
    # Un token valide ne dépend d'aucun état du serveur : il survit donc à un redémarrage.
    valid = jwt.encode(claims, secret, "HS256")
    response = client.get("/api/auth/me", headers={"Authorization": f"Bearer {valid}"})
    assert response.status_code == 200


def test_user_search_does_not_expose_strangers(flat, register) -> None:
    stranger = register("Sarah")
    names = {u["email"] for u in flat.amine.get("/users/search?q=sar").json()["users"]}
    assert names == {flat.sara.email}
    exact = flat.amine.get(f"/users/search?q={stranger.email}").json()["users"]
    assert [u["email"] for u in exact] == [stranger.email]
    assert flat.amine.get("/users/search?q=%25%25").json()["users"] == []
