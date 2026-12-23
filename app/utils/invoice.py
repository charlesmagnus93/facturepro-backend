from datetime import date

from sqlalchemy.orm import Session
from sqlalchemy import func

from app.models.invoice import Invoice
from app.models.user import User


def generate_invoice_number(db: Session, user_id: int) -> str:
    # Verrouille le compte jusqu'au commit : deux créations simultanées
    # ne peuvent pas obtenir le même numéro.
    db.query(User.id).filter(User.id == user_id).with_for_update().one()

    count = db.query(func.count(Invoice.id)).filter(
        Invoice.user_id == user_id
    ).scalar() or 0

    next_number = count + 1
    today = date.today().strftime("%Y%m%d")
    return f"FAC-{today}-{next_number:04d}"
