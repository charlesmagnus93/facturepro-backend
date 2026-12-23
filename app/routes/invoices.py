from fastapi import APIRouter, Depends, HTTPException

from fastapi.responses import Response

from sqlalchemy.orm import Session

from app.db.session import get_db

from app.models.user import User

from app.core.dependencies import get_current_user

from app.core.exceptions import (
    DuplicateInvoiceNumberError,
    InvalidCancellationError,
    InvalidDueDateError,
    InvalidPaymentError,
    NotFoundError,
)

from app.schemas.invoice import (
    InvoiceCreate,
    InvoiceDueDate,
    InvoicePayment,
    InvoiceResponse,
)

from app.services.invoice_service import (
    cancel_invoice,
    change_due_date,
    create_new_invoice,
    list_invoices,
    list_unpaid_invoices,
    generate_invoice_pdf_service,
    register_invoice_payment,
    remove_invoice_payment,
)

router = APIRouter(prefix="/invoices", tags=["Invoices"])


@router.post("/", response_model=InvoiceResponse)
def create(
    payload: InvoiceCreate,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):

    try:

        return create_new_invoice(db=db, user_id=current_user.id, payload=payload)

    except DuplicateInvoiceNumberError as e:

        raise HTTPException(status_code=409, detail=str(e))


@router.get("/", response_model=list[InvoiceResponse])
def get_all(
    db: Session = Depends(get_db), current_user: User = Depends(get_current_user)
):

    return list_invoices(db, current_user.id)


@router.get("/unpaid", response_model=list[InvoiceResponse])
def get_unpaid(
    db: Session = Depends(get_db), current_user: User = Depends(get_current_user)
):

    return list_unpaid_invoices(db, current_user.id)


@router.get("/{invoice_id}/pdf")
def download_pdf(
    invoice_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):

    pdf = generate_invoice_pdf_service(db, invoice_id, current_user.id)

    return Response(
        content=pdf,
        media_type="application/pdf",
        headers={"Content-Disposition": f"inline; filename=invoice-{invoice_id}.pdf"},
    )


@router.patch("/{invoice_id}/due-date", response_model=InvoiceResponse)
def update_due_date(
    invoice_id: int,
    payload: InvoiceDueDate,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):

    try:

        return change_due_date(db, invoice_id, current_user.id, payload.due_date)

    except NotFoundError as e:

        raise HTTPException(status_code=404, detail=str(e))

    except InvalidDueDateError as e:

        raise HTTPException(status_code=409, detail=str(e))


@router.post("/{invoice_id}/pay")
def pay_invoice(
    invoice_id: int,
    payload: InvoicePayment,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):

    try:

        invoice = register_invoice_payment(
            db=db, invoice_id=invoice_id, user_id=current_user.id, payload=payload
        )

    except NotFoundError as e:

        raise HTTPException(status_code=404, detail=str(e))

    except InvalidPaymentError as e:

        raise HTTPException(status_code=409, detail=str(e))

    return {
        "message": "Payment registered",
        "invoice_status": invoice.status,
        "amount_paid": invoice.amount_paid,
    }


@router.delete("/{invoice_id}/payments/{payment_id}", response_model=InvoiceResponse)
def remove_payment(
    invoice_id: int,
    payment_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):

    try:

        return remove_invoice_payment(db, invoice_id, current_user.id, payment_id)

    except NotFoundError as e:

        raise HTTPException(status_code=404, detail=str(e))


@router.post("/{invoice_id}/cancel", response_model=InvoiceResponse)
def cancel(
    invoice_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):

    try:

        return cancel_invoice(db, invoice_id, current_user.id)

    except NotFoundError as e:

        raise HTTPException(status_code=404, detail=str(e))

    except InvalidCancellationError as e:

        raise HTTPException(status_code=409, detail=str(e))
