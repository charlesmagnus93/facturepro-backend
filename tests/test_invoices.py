from concurrent.futures import ThreadPoolExecutor

import pytest

from tests.conftest import add_client, add_invoice


def pay(api, invoice_id, amount):
    return api.post(f"/invoices/{invoice_id}/pay", json={"amount": amount})


@pytest.fixture
def invoice(account):
    """Facture de 10 000 FCFA."""
    return add_invoice(account, add_client(account)).json()


def test_two_accounts_can_use_the_same_number(make_account):
    numbers = []
    for phone in ("90000001", "90000002"):
        api = make_account(phone)
        response = add_invoice(api, add_client(api))
        assert response.status_code == 200
        numbers.append(response.json()["invoice_number"])

    assert numbers[0] == numbers[1]


def test_numbers_follow_each_other(account):
    client_id = add_client(account)
    numbers = [add_invoice(account, client_id).json()["invoice_number"] for _ in range(3)]
    assert [n[-4:] for n in numbers] == ["0001", "0002", "0003"]


def test_simultaneous_creations_get_distinct_numbers(account):
    client_id = add_client(account)
    with ThreadPoolExecutor(8) as pool:
        responses = list(pool.map(lambda _: add_invoice(account, client_id), range(8)))

    assert [r.status_code for r in responses] == [200] * 8
    suffixes = sorted(r.json()["invoice_number"][-4:] for r in responses)
    assert suffixes == [f"{n:04d}" for n in range(1, 9)]


def test_total_and_items_are_saved(invoice):
    assert invoice["total_amount"] == 10000
    assert invoice["amount_paid"] == 0
    assert len(invoice["items"]) == 1


@pytest.mark.parametrize("amount", [0, -3000])
def test_non_positive_payment_is_refused(account, invoice, amount):
    assert pay(account, invoice["id"], amount).status_code == 422
    assert account.get("/invoices/").json()[0]["amount_paid"] == 0


def test_payment_above_remaining_is_refused(account, invoice):
    assert pay(account, invoice["id"], 4000).status_code == 200
    response = pay(account, invoice["id"], 6001)
    assert response.status_code == 409
    assert "6000.00" in response.json()["detail"]
    assert account.get("/invoices/").json()[0]["amount_paid"] == 4000


def test_deposit_then_balance(account, invoice):
    pay(account, invoice["id"], 4000)
    listed = account.get("/invoices/").json()[0]
    assert (listed["status"], listed["amount_paid"]) == ("partially_paid", 4000)

    # Calcul fait par le bouton « Marquer Payée » de l'interface.
    remaining = listed["total_amount"] - listed["amount_paid"]
    assert pay(account, invoice["id"], remaining).json()["invoice_status"] == "paid"
    assert pay(account, invoice["id"], 1).status_code == 409


def test_simultaneous_payments_cannot_exceed_total(account, invoice):
    with ThreadPoolExecutor(5) as pool:
        codes = list(pool.map(lambda _: pay(account, invoice["id"], 4000).status_code, range(5)))

    assert sorted(codes) == [200, 200, 409, 409, 409]
    assert account.get("/invoices/").json()[0]["amount_paid"] == 8000


def test_cannot_pay_another_accounts_invoice(make_account, invoice):
    assert pay(make_account("90000002"), invoice["id"], 1000).status_code == 404
