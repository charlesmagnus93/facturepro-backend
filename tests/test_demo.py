import pytest

from app.db.database import SessionLocal
from app.scripts.demo import DEMO_PASSWORD, DEMO_PHONE, fill_demo_account
from tests.conftest import add_client, add_invoice


def fill(whatsapp=None):
    with SessionLocal() as db:
        fill_demo_account(db, whatsapp)


def test_demo_can_be_replayed_without_touching_other_accounts(account):
    add_invoice(account, add_client(account))

    fill()
    fill("90000000")

    assert len(account.get("/invoices/").json()) == 1

    token = account.post(
        "/auth/login", data={"username": DEMO_PHONE, "password": DEMO_PASSWORD}
    ).json()["access_token"]
    headers = {"Authorization": f"Bearer {token}"}
    invoices = account.get("/invoices/", headers=headers).json()
    unpaid = account.get("/invoices/unpaid", headers=headers).json()

    assert len(invoices) == 13
    assert [i["days_late"] > 0 for i in unpaid] == [True] * 4 + [False] * 2
    assert {i["client"]["phone"] for i in unpaid} == {"90000000", None}


def test_demo_refuses_to_replace_a_real_account(make_account):
    real = make_account(DEMO_PHONE)
    add_client(real)

    with pytest.raises(SystemExit):
        fill()

    assert len(real.get("/clients/").json()) == 1
