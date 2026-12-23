from sqlalchemy.orm import Session

from datetime import date, datetime

from app.models.invoice import Invoice
from app.models.invoice_item import InvoiceItem
from app.models.payment import Payment

from app.repositories.invoice_repository import (
    create_invoice,
    get_invoice_for_update,
    get_invoices,
    get_unpaid_invoices,
    invoice_number_exists,
    update_invoice,
)

from app.repositories.client_repository import get_client_by_id


from app.utils.invoice import generate_invoice_number, lock_account

from app.core.exceptions import (
    DuplicateInvoiceNumberError,
    InvalidCancellationError,
    InvalidDueDateError,
    InvalidPaymentError,
    NotFoundError,
)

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

    lock_account(db, user_id)

    invoice_number = (payload.invoice_number or "").strip()

    if not invoice_number:
        invoice_number = generate_invoice_number(db, user_id)
    elif invoice_number_exists(db, user_id, invoice_number):
        raise DuplicateInvoiceNumberError(
            f"Vous avez déjà une facture n° {invoice_number}."
        )

    # Facture et lignes sont enregistrées en une seule transaction.
    invoice = Invoice(
        invoice_number=invoice_number,
        issue_date=payload.issue_date or date.today(),
        due_date=payload.due_date,
        user_id=user_id,
        client_id=payload.client_id,
        status=InvoiceStatus.PENDING,
        items=items,
        total_amount=sum(item.total_price for item in items),
    )

    return create_invoice(db, invoice)


def list_invoices(db: Session, user_id: int):

    return get_invoices(db, user_id)


def list_unpaid_invoices(db: Session, user_id: int):

    return get_unpaid_invoices(db, user_id)


def generate_invoice_pdf_service(db: Session, invoice_id: int, user_id: int):

    invoice = get_invoice_by_id(db, invoice_id, user_id)

    if not invoice:
        raise Exception("Invoice not found")

    pdf = generate_invoice_pdf(invoice)

    return pdf


def change_due_date(db: Session, invoice_id: int, user_id: int, due_date: date | None):

    invoice = get_invoice_for_update(db, invoice_id, user_id)

    if not invoice:
        raise NotFoundError("Facture introuvable.")

    if invoice.status in (InvoiceStatus.PAID, InvoiceStatus.CANCELLED):
        raise InvalidDueDateError("Cette facture n'est plus à encaisser.")

    if due_date and due_date < invoice.issue_date:
        raise InvalidDueDateError(
            "L'échéance ne peut pas précéder la date de la facture "
            f"({invoice.issue_date:%d/%m/%Y})."
        )

    invoice.due_date = due_date

    return update_invoice(db, invoice)


def register_invoice_payment(db: Session, invoice_id: int, user_id: int, payload):

    invoice = get_invoice_for_update(db, invoice_id, user_id)

    if not invoice:
        raise NotFoundError("Facture introuvable.")

    if invoice.status == InvoiceStatus.CANCELLED:
        raise InvalidPaymentError("Cette facture est annulée.")

    amount = round(payload.amount, 2)

    if invoice.remaining <= 0:
        raise InvalidPaymentError("Cette facture est déjà payée.")

    if amount <= 0:
        raise InvalidPaymentError("Le montant doit être supérieur à zéro.")

    if amount > invoice.remaining:
        raise InvalidPaymentError(
            f"Le montant dépasse le reste à payer ({invoice.remaining:.2f} FCFA)."
        )

    invoice.payments.append(
        Payment(
            amount=amount,
            paid_on=payload.paid_on or date.today(),
            method=payload.method.value if payload.method else None,
        )
    )

    refresh_paid_state(invoice)

    return update_invoice(db, invoice)


def remove_invoice_payment(db: Session, invoice_id: int, user_id: int, payment_id: int):

    invoice = get_invoice_for_update(db, invoice_id, user_id)

    payment = invoice and next((p for p in invoice.payments if p.id == payment_id), None)

    if not payment:
        raise NotFoundError("Versement introuvable.")

    invoice.payments.remove(payment)

    refresh_paid_state(invoice)

    return update_invoice(db, invoice)


def refresh_paid_state(invoice: Invoice):
    """Recalcule le cumul versé et le statut d'après les versements."""

    invoice.amount_paid = round(sum(p.amount for p in invoice.payments), 2)

    if invoice.remaining <= 0:

        invoice.status = InvoiceStatus.PAID

        invoice.paid_at = datetime.utcnow()

    else:

        invoice.status = (
            InvoiceStatus.PARTIALLY_PAID if invoice.payments else InvoiceStatus.PENDING
        )

        invoice.paid_at = None


def cancel_invoice(db: Session, invoice_id: int, user_id: int):

    invoice = get_invoice_for_update(db, invoice_id, user_id)

    if not invoice:
        raise NotFoundError("Facture introuvable.")

    if invoice.status == InvoiceStatus.CANCELLED:
        raise InvalidCancellationError("Cette facture est déjà annulée.")

    if invoice.payments:
        raise InvalidCancellationError(
            "Cette facture a reçu un versement. Supprimez-le avant de l'annuler."
        )

    invoice.status = InvoiceStatus.CANCELLED

    return update_invoice(db, invoice)
