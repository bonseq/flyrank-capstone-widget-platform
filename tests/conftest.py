import os

import pytest
from alembic import command
from alembic.config import Config
from fastapi.testclient import TestClient
from sqlalchemy import create_engine
from sqlalchemy.engine import make_url
from sqlalchemy.orm import Session

os.environ["JWT_SECRET"] = "test-only-signing-secret-with-more-than-thirty-two-bytes"

from app.core.config import get_settings  # noqa: E402
from app.database import get_session  # noqa: E402
from app.main import app  # noqa: E402
from app.seed import seed_demo  # noqa: E402

PASSWORDS = {
    "DEMO_PASSWORD_A": "test-client-a-password",
    "DEMO_PASSWORD_B": "test-client-b-password",
}


@pytest.fixture(autouse=True)
def deterministic_settings(monkeypatch):
    for name, value in {
        "GEO_MODE": "mock",
        "GEO_MOCK_A_DOWN": "false",
        "GEO_MOCK_B_DOWN": "false",
        "NOTIFICATION_MODE": "console",
        "RATE_LIMIT_REQUESTS": "20",
        "RATE_LIMIT_WINDOW_SECONDS": "60",
    }.items():
        monkeypatch.setenv(name, value)
    get_settings.cache_clear()
    yield
    get_settings.cache_clear()


@pytest.fixture(scope="session")
def engine():
    raw_url = os.environ.get("TEST_DATABASE_URL")
    if not raw_url:
        pytest.fail("Set TEST_DATABASE_URL or use docker compose --profile test run --rm test")
    url = make_url(raw_url)
    if url.get_backend_name() != "postgresql" or not (url.database or "").endswith("_test"):
        pytest.fail("Tests require PostgreSQL and a database name ending in _test")
    config = Config("alembic.ini")
    config.attributes["database_url"] = raw_url
    # Verify migration reversibility on the dedicated, disposable test database.
    command.upgrade(config, "head")
    command.downgrade(config, "base")
    command.upgrade(config, "head")
    command.check(config)
    engine = create_engine(url, hide_parameters=True)
    yield engine
    engine.dispose()


@pytest.fixture
def session(engine):
    with engine.connect() as connection:
        transaction = connection.begin()
        with Session(
            bind=connection, join_transaction_mode="create_savepoint", expire_on_commit=False
        ) as session:
            yield session
        transaction.rollback()


@pytest.fixture
def demo(session):
    seed_demo(session, PASSWORDS)


@pytest.fixture
def client(session, demo):
    def override():
        yield session

    app.dependency_overrides[get_session] = override
    try:
        with TestClient(app) as client:
            yield client
    finally:
        app.dependency_overrides.clear()


@pytest.fixture
def auth(client):
    def headers(tenant="a"):
        response = client.post(
            "/api/auth/login",
            json={
                "email": f"admin.{tenant}@example.com",
                "password": PASSWORDS[f"DEMO_PASSWORD_{tenant.upper()}"],
            },
        )
        assert response.status_code == 200, response.text
        return {"Authorization": f"Bearer {response.json()['access_token']}"}

    return headers


@pytest.fixture
def widget_body():
    return {
        "kind": "contact",
        "title": "Solicitá información",
        "fields": [
            {"name": "email", "label": "Email", "type": "email"},
            {"name": "message", "label": "Mensaje", "type": "textarea", "max_length": 2000},
        ],
    }
