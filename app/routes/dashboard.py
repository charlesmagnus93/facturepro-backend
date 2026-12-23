from datetime import date

from fastapi import APIRouter, Depends

from sqlalchemy.orm import Session

from sqlalchemy import func

from app.db.session import get_db

from app.models.invoice import Invoice

from app.models.client import Client

from app.models.payment import Payment

from app.models.user import User

from app.enums.invoice_status import InvoiceStatus

from app.core.dependencies import get_current_user

router = APIRouter(prefix="/dashboard", tags=["Dashboard"])


@router.get("/")
def dashboard(
    db: Session = Depends(get_db), current_user: User = Depends(get_current_user)
):

    clients_count = db.query(Client).filter(Client.user_id == current_user.id).count()

    invoices_count = (
        db.query(Invoice).filter(Invoice.user_id == current_user.id).count()
    )

    total_invoiced = (
        db.query(func.sum(Invoice.total_amount))
        .filter(
            Invoice.user_id == current_user.id,
            Invoice.status != InvoiceStatus.CANCELLED,
        )
        .scalar()
        or 0
    )

    total_paid = (
        db.query(func.sum(Invoice.amount_paid))
        .filter(Invoice.user_id == current_user.id)
        .scalar()
        or 0
    )

    unpaid = total_invoiced - total_paid

    # Encaissements des douze derniers mois, au mois où l'argent a été reçu.
    today = date.today()
    first_month = date(
        today.year if today.month == 12 else today.year - 1, today.month % 12 + 1, 1
    )
    month = func.to_char(Payment.paid_on, "YYYY-MM")

    monthly_revenue = (
        db.query(month, func.sum(Payment.amount))
        .join(Payment.invoice)
        .filter(Invoice.user_id == current_user.id, Payment.paid_on >= first_month)
        .group_by(month)
        .order_by(month)
        .all()
    )

    return {
        "clients": clients_count,
        "invoices": invoices_count,
        "total_invoiced": total_invoiced,
        "total_paid": total_paid,
        "unpaid": unpaid,
        "monthly_revenue": [[number, total] for number, total in monthly_revenue],
    }
