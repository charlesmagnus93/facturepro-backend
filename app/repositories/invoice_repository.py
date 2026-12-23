from sqlalchemy.orm import Session, joinedload, selectinload

from app.models.invoice import Invoice

from app.enums.invoice_status import InvoiceStatus


def listed_with():
    """Relations affichées dans les listes, à charger d'avance."""

    return (
        joinedload(Invoice.client),
        selectinload(Invoice.items),
        selectinload(Invoice.payments),
    )


def create_invoice(db: Session, invoice: Invoice):

    db.add(invoice)
    db.commit()
    db.refresh(invoice)

    return invoice


def get_invoices(db: Session, user_id: int):

    return (
        db.query(Invoice)
        .options(*listed_with())
        .filter(Invoice.user_id == user_id)
        .order_by(Invoice.id.desc())
        .all()
    )


def get_unpaid_invoices(db: Session, user_id: int):
    """Factures à encaisser, les plus en retard d'abord, sans échéance à la fin."""

    return (
        db.query(Invoice)
        .options(*listed_with())
        .filter(
            Invoice.user_id == user_id,
            Invoice.status.notin_([InvoiceStatus.PAID, InvoiceStatus.CANCELLED]),
        )
        .order_by(Invoice.due_date.asc().nulls_last(), Invoice.id)
        .all()
    )


def invoice_number_exists(db: Session, user_id: int, invoice_number: str) -> bool:

    return (
        db.query(Invoice.id)
        .filter(Invoice.user_id == user_id, Invoice.invoice_number == invoice_number)
        .first()
        is not None
    )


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
