from datetime import date, timedelta

from tests.conftest import add_client, add_invoice


def day(offset: int) -> str:
    return (date.today() + timedelta(days=offset)).isoformat()


def add_dated(api, client_id, due, **fields):
    return add_invoice(api, client_id, issue_date=day(-60), due_date=due, **fields).json()


def test_unpaid_are_sorted_by_delay(account):
    client_id = add_client(account)
    undated = add_invoice(account, client_id).json()
    future = add_dated(account, client_id, day(5))
    late = add_dated(account, client_id, day(-3))
    very_late = add_dated(account, client_id, day(-20))
    paid = add_dated(account, client_id, day(-30))
    account.post(f"/invoices/{paid['id']}/pay", json={"amount": 10000})

    unpaid = account.get("/invoices/unpaid").json()

    assert [i["id"] for i in unpaid] == [
        very_late["id"], late["id"], future["id"], undated["id"]
    ]
    assert [i["days_late"] for i in unpaid] == [20, 3, 0, 0]
    assert unpaid[0]["client"]["name"] == "Client"


def test_due_today_is_not_late(account):
    assert add_dated(account, add_client(account), day(0))["days_late"] == 0


def test_partial_payment_lowers_remaining(account):
    invoice = add_dated(account, add_client(account), day(-3))
    account.post(f"/invoices/{invoice['id']}/pay", json={"amount": 4000})
    assert account.get("/invoices/unpaid").json()[0]["remaining"] == 6000


def test_unpaid_only_shows_own_invoices(make_account, account):
    add_dated(account, add_client(account), day(-3))
    assert make_account("90000002").get("/invoices/unpaid").json() == []


def test_due_date_before_issue_date_is_refused(account):
    response = add_invoice(
        account, add_client(account), issue_date=day(0), due_date=day(-1)
    )
    assert response.status_code == 422


def test_existing_invoice_number_is_kept_and_unique(account):
    client_id = add_client(account)
    first = add_invoice(account, client_id, invoice_number=" 2026/118 ")
    assert first.json()["invoice_number"] == "2026/118"

    duplicate = add_invoice(account, client_id, invoice_number="2026/118")
    assert duplicate.status_code == 409
    assert "2026/118" in duplicate.json()["detail"]


def test_generated_number_skips_a_manual_one(account):
    client_id = add_client(account)
    today = date.today().strftime("%Y%m%d")
    add_invoice(account, client_id, invoice_number=f"FAC-{today}-0002")
    generated = add_invoice(account, client_id).json()["invoice_number"]
    assert generated == f"FAC-{today}-0003"


def test_company_tax_ids_are_saved(account):
    account.put("/users/me/company", json={"company_nif": "1000", "company_rccm": "TG-1"})
    me = account.get("/users/me").json()
    assert (me["company_nif"], me["company_rccm"]) == ("1000", "TG-1")


def test_pdf_with_dates(account):
    invoice = add_dated(account, add_client(account), day(-3))
    response = account.get(f"/invoices/{invoice['id']}/pdf")
    assert response.content.startswith(b"%PDF")


def test_due_date_can_be_set_changed_and_removed(account):
    invoice = add_dated(account, add_client(account), None)
    url = f"/invoices/{invoice['id']}/due-date"

    assert account.patch(url, json={"due_date": day(-4)}).json()["days_late"] == 4
    assert account.patch(url, json={"due_date": day(4)}).json()["days_late"] == 0
    assert account.patch(url, json={"due_date": None}).json()["due_date"] is None


def test_due_date_change_is_refused(make_account, account):
    client_id = add_client(account)
    url = f"/invoices/{add_dated(account, client_id, None)['id']}/due-date"

    assert account.patch(url, json={"due_date": day(-61)}).status_code == 409
    assert account.patch(url, json={}).status_code == 422
    other = make_account("90000002")
    assert other.patch(url, json={"due_date": day(1)}).status_code == 404

    account.post(url.replace("due-date", "pay"), json={"amount": 10000})
    assert account.patch(url, json={"due_date": day(1)}).status_code == 409
