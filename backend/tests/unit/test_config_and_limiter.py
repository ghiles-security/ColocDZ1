import pytest
from pydantic import ValidationError

from app.core.config import Settings
from app.core.errors import TooManyRequestsError
from app.services.login_limiter import LoginLimiter

SECRET = "x" * 32


@pytest.mark.parametrize("scheme", ["postgres", "postgresql"])
def test_hosted_database_urls_use_psycopg(scheme: str) -> None:
    settings = Settings(database_url=f"{scheme}://u:p@host/db?sslmode=require", jwt_secret=SECRET)
    assert settings.database_url == "postgresql+psycopg://u:p@host/db?sslmode=require"


def test_refuses_to_start_with_sqlite_or_a_weak_secret() -> None:
    with pytest.raises(ValidationError):
        Settings(database_url="sqlite:///colocdz.db", jwt_secret=SECRET)
    with pytest.raises(ValidationError):
        Settings(database_url="postgresql://u:p@host/db", jwt_secret="court")


def test_cors_never_allows_a_wildcard() -> None:
    settings = Settings(
        database_url="postgresql://h/db",
        jwt_secret=SECRET,
        allowed_origins="*, https://colocdz.example/ ,",
    )
    assert settings.cors_origins == ["https://colocdz.example"]


def test_login_limiter_blocks_then_forgets() -> None:
    now = [0.0]
    limiter = LoginLimiter(max_failures=2, window_seconds=60, clock=lambda: now[0])
    limiter.record_failure("a@example.com")
    limiter.check("a@example.com")
    limiter.record_failure("a@example.com")
    with pytest.raises(TooManyRequestsError):
        limiter.check("a@example.com")
    limiter.check("b@example.com")
    now[0] = 61
    limiter.check("a@example.com")
