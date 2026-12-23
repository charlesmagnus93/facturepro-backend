import os

import pytest
from sqlalchemy.engine import make_url

TEST_DATABASE_URL = os.environ.get(
    "TEST_DATABASE_URL", "postgresql://admin:admin123@localhost:5432/facturepro_test"
)

# Les tests vident la base : on refuse toute base qui n'est pas dédiée aux tests.
if not (make_url(TEST_DATABASE_URL).database or "").endswith("_test"):
    raise RuntimeError("TEST_DATABASE_URL doit pointer vers une base finissant par _test")

# À définir avant l'import de l'application, qui lit sa configuration au chargement.
os.environ.update(
    APP_NAME="FacturePro tests",
    DATABASE_URL=TEST_DATABASE_URL,
    SECRET_KEY="cle-de-test",
    ALGORITHM="HS256",
    ACCESS_TOKEN_EXPIRE_MINUTES="60",
)

from alembic import command  # noqa: E402
from alembic.config import Config  # noqa: E402
from fastapi.testclient import TestClient  # noqa: E402
from sqlalchemy import text  # noqa: E402

from app.core.rate_limit import login_limiter  # noqa: E402
from app.core.security import create_access_token, hash_password  # noqa: E402
from app.db.database import SessionLocal, engine  # noqa: E402
from app.main import app  # noqa: E402
from app.repositories.user_repository import create_user  # noqa: E402


@pytest.fixture(scope="session", autouse=True)
def schema():
    with engine.begin() as connection:
        connection.execute(text("DROP SCHEMA public CASCADE"))
        connection.execute(text("CREATE SCHEMA public"))
    command.upgrade(Config("alembic.ini"), "head")


@pytest.fixture(autouse=True)
def clean_tables(schema):
    with engine.begin() as connection:
        connection.execute(
            text("TRUNCATE payments, invoice_items, invoices, clients, users RESTART IDENTITY")
        )


@pytest.fixture(autouse=True)
def reset_login_limit():
    login_limiter.requests.clear()


@pytest.fixture
def make_account():
    """Crée un compte et renvoie un client HTTP déjà connecté."""

    def _make(phone: str) -> TestClient:
        with SessionLocal() as db:
            user = create_user(db, phone, hash_password("secret1"), f"Compte {phone}")
            token = create_access_token({"sub": str(user.id)})
        return TestClient(app, headers={"Authorization": f"Bearer {token}"})

    return _make


@pytest.fixture
def account(make_account):
    return make_account("90000001")


def add_client(api: TestClient) -> int:
    return api.post("/clients/", json={"name": "Client"}).json()["id"]


def add_invoice(api: TestClient, client_id: int, unit_price: float = 5000, **fields):
    return api.post(
        "/invoices/",
        json={
            "client_id": client_id,
            **fields,
            "items": [
                {"description": "Service", "quantity": 2, "unit_price": unit_price}
            ],
        },
    )
