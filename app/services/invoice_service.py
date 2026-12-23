from sqlalchemy.orm import Session

from datetime import datetime

from app.models.invoice import Invoice
from app.models.invoice_item import InvoiceItem

from app.repositories.invoice_repository import (
    create_invoice,
    get_invoice_for_update,
    get_invoices,
    update_invoice,
)

from app.repositories.client_repository import get_client_by_id


from app.utils.invoice import generate_invoice_number

from app.core.exceptions import InvalidPaymentError, NotFoundError

from app.enums.invoice_status import InvoiceStatus

from app.utils.pdf import generate_invoice_pdf

from app.repositories.invoice_repository import get_invoice_by_id


def create_new_invoice(db: Session, user_id: int, payload):

    client = get_client_by_id(db, payload.client_id, user_id)

    if not client:
        raise Exception("Client not found")

    items = [
        InvoiceItem(
            description=item.description,
            quantity=item.quantity,
            unit_price=item.unit_price,
            total_price=item.quantity * item.unit_price,
        )
        for item in payload.items
    ]

    # Facture et lignes sont enregistrées en une seule transaction.
    invoice = Invoice(
        invoice_number=generate_invoice_number(db, user_id),
        user_id=user_id,
        client_id=payload.client_id,
        status=InvoiceStatus.PENDING,
        items=items,
        total_amount=sum(item.total_price for item in items),
    )

    return create_invoice(db, invoice)


def list_invoices(db: Session, user_id: int):

    return get_invoices(db, user_id)


def generate_invoice_pdf_service(db: Session, invoice_id: int, user_id: int):

    invoice = get_invoice_by_id(db, invoice_id, user_id)

    if not invoice:
        raise Exception("Invoice not found")

    pdf = generate_invoice_pdf(invoice)

    return pdf


def register_invoice_payment(db: Session, invoice_id: int, user_id: int, amount: float):

    invoice = get_invoice_for_update(db, invoice_id, user_id)

    if not invoice:
        raise NotFoundError("Facture introuvable.")

    if invoice.status == InvoiceStatus.CANCELLED:
        raise InvalidPaymentError("Cette facture est annulée.")

    already_paid = invoice.amount_paid or 0
    remaining = round((invoice.total_amount or 0) - already_paid, 2)

    if remaining <= 0:
        raise InvalidPaymentError("Cette facture est déjà payée.")

    if round(amount, 2) <= 0:
        raise InvalidPaymentError("Le montant doit être supérieur à zéro.")

    if round(amount, 2) > remaining:
        raise InvalidPaymentError(
            f"Le montant dépasse le reste à payer ({remaining:.2f} FCFA)."
        )

    invoice.amount_paid = round(already_paid + amount, 2)

    if invoice.amount_paid >= round(invoice.total_amount, 2):

        invoice.status = InvoiceStatus.PAID

        invoice.paid_at = datetime.utcnow()

    else:

        invoice.status = InvoiceStatus.PARTIALLY_PAID

    update_invoice(db, invoice)

    return invoice
