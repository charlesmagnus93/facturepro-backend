from tests.conftest import add_client, add_invoice


def test_client_with_invoices_is_kept(account):
    client_id = add_client(account)
    add_invoice(account, client_id)

    response = account.delete(f"/clients/{client_id}")

    assert response.status_code == 409
    assert response.json()["detail"] == (
        "Ce client a des factures : il ne peut pas être supprimé."
    )
    assert len(account.get("/clients/").json()) == 1


def test_client_without_invoice_is_deleted(account):
    client_id = add_client(account)
    assert account.delete(f"/clients/{client_id}").status_code == 200
    assert account.get("/clients/").json() == []


def test_unknown_client(account):
    assert account.delete("/clients/999").status_code == 404
