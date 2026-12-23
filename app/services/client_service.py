from sqlalchemy.orm import Session

from sqlalchemy.exc import IntegrityError

from app.core.exceptions import ClientHasInvoicesError, NotFoundError

from app.repositories.invoice_repository import client_has_invoices

from app.repositories.client_repository import (
    create_client,
    get_clients,
    get_client_by_id,
    delete_client,
    update_client,
)


def create_new_client(db: Session, user_id: int, payload):
    return create_client(db, user_id, payload)


def list_clients(db: Session, user_id: int):
    return get_clients(db, user_id)


def change_client(db: Session, client_id: int, user_id: int, payload):

    client = get_client_by_id(db, client_id, user_id)

    if not client:
        raise NotFoundError("Client introuvable.")

    return update_client(db, client, payload)


def remove_client(db: Session, client_id: int, user_id: int):

    client = get_client_by_id(db, client_id, user_id)

    if not client:
        raise NotFoundError("Client introuvable.")

    message = "Ce client a des factures : il ne peut pas être supprimé."

    if client_has_invoices(db, client_id):
        raise ClientHasInvoicesError(message)

    try:
        delete_client(db, client)
    except IntegrityError:
        # Une facture a été créée entre la vérification et la suppression.
        db.rollback()
        raise ClientHasInvoicesError(message)

    return True
