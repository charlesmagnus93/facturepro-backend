from sqlalchemy.orm import Session, joinedload

from app.models.invoice import Invoice


def create_invoice(db: Session, invoice: Invoice):

    db.add(invoice)
    db.commit()
    db.refresh(invoice)

    return invoice


def get_invoices(db: Session, user_id: int):

    return db.query(Invoice).filter(Invoice.user_id == user_id).all()


def get_invoice_by_id(db: Session, invoice_id: int, user_id: int):

    return (
        db.query(Invoice)
        .options(joinedload(Invoice.client), joinedload(Invoice.owner), joinedload(Invoice.items))
        .filter(Invoice.id == invoice_id, Invoice.user_id == user_id)
        .first()
    )


def get_invoice_for_update(db: Session, invoice_id: int, user_id: int):
    """Verrouille la facture jusqu'au commit, pour que deux paiements
    simultanés ne lisent pas le même montant déjà payé."""

    return (
        db.query(Invoice)
        .filter(Invoice.id == invoice_id, Invoice.user_id == user_id)
        .with_for_update()
        .first()
    )


def client_has_invoices(db: Session, client_id: int) -> bool:

    return db.query(Invoice.id).filter(Invoice.client_id == client_id).first() is not None


def update_invoice(db: Session, invoice):

    db.commit()
    db.refresh(invoice)

    return invoice
