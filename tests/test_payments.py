from datetime import date, timedelta

import pytest

from tests.conftest import add_client, add_invoice


@pytest.fixture
def invoice(account):
    """Facture de 10 000 FCFA."""
    return add_invoice(account, add_client(account)).json()


def pay(api, invoice, amount, **fields):
    return api.post(f"/invoices/{invoice['id']}/pay", json={"amount": amount, **fields})


def only_invoice(api):
    return api.get("/invoices/").json()[0]


def test_payments_are_listed_by_date(account, invoice):
    yesterday = (date.today() - timedelta(days=1)).isoformat()
    pay(account, invoice, 4000)
    pay(account, invoice, 1000, paid_on=yesterday, method="flooz")

    listed = only_invoice(account)

    assert [(p["amount"], p["paid_on"], p["method"]) for p in listed["payments"]] == [
        (1000, yesterday, "flooz"),
        (4000, date.today().isoformat(), None),
    ]
    assert listed["amount_paid"] == 5000


def test_future_date_and_unknown_method_are_refused(account, invoice):
    tomorrow = (date.today() + timedelta(days=1)).isoformat()
    assert pay(account, invoice, 1000, paid_on=tomorrow).status_code == 422
    assert pay(account, invoice, 1000, method="troc").status_code == 422


def test_removing_payments_reopens_the_invoice(account, invoice):
    pay(account, invoice, 4000)
    pay(account, invoice, 6000)
    first, second = only_invoice(account)["payments"]
    url = f"/invoices/{invoice['id']}/payments"

    after = account.delete(f"{url}/{second['id']}").json()
    assert (after["status"], after["remaining"]) == ("partially_paid", 6000)

    after = account.delete(f"{url}/{first['id']}").json()
    assert (after["status"], after["remaining"], after["payments"]) == ("pending", 10000, [])
    assert account.delete(f"{url}/{first['id']}").status_code == 404


def test_other_account_cannot_remove_or_cancel(make_account, account, invoice):
    pay(account, invoice, 4000)
    payment = only_invoice(account)["payments"][0]
    other = make_account("90000002")

    assert other.delete(f"/invoices/{invoice['id']}/payments/{payment['id']}").status_code == 404
    assert other.post(f"/invoices/{invoice['id']}/cancel").status_code == 404


def test_cancelled_invoice_is_no_longer_due(account, invoice):
    assert account.post(f"/invoices/{invoice['id']}/cancel").json()["status"] == "cancelled"

    assert account.get("/invoices/unpaid").json() == []
    assert account.get("/dashboard/").json()["total_invoiced"] == 0
    assert pay(account, invoice, 1000).status_code == 409
    assert account.post(f"/invoices/{invoice['id']}/cancel").status_code == 409
    assert account.get(f"/invoices/{invoice['id']}/pdf").status_code == 200


def test_invoice_with_payment_cannot_be_cancelled(account, invoice):
    pay(account, invoice, 1000)
    assert account.post(f"/invoices/{invoice['id']}/cancel").status_code == 409


def test_monthly_revenue_covers_the_last_twelve_months(account, invoice):
    today = date.today()
    pay(account, invoice, 3000)
    # Même mois de l'an dernier : juste avant la période affichée.
    pay(account, invoice, 2000, paid_on=today.replace(year=today.year - 1, day=1).isoformat())

    assert account.get("/dashboard/").json()["monthly_revenue"] == [[f"{today:%Y-%m}", 3000]]
