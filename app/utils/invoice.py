from datetime import date

from sqlalchemy.orm import Session
from sqlalchemy import func

from app.models.invoice import Invoice
from app.models.user import User

from app.repositories.invoice_repository import invoice_number_exists


def lock_account(db: Session, user_id: int) -> None:
    """Verrouille le compte jusqu'au commit : deux créations simultanées
    ne peuvent pas obtenir le même numéro."""
    db.query(User.id).filter(User.id == user_id).with_for_update().one()


def generate_invoice_number(db: Session, user_id: int) -> str:
    """À appeler après `lock_account`."""
    count = db.query(func.count(Invoice.id)).filter(
        Invoice.user_id == user_id
    ).scalar() or 0

    next_number = count + 1
    today = date.today().strftime("%Y%m%d")

    # Un numéro saisi à la main peut déjà occuper la place.
    while invoice_number_exists(db, user_id, f"FAC-{today}-{next_number:04d}"):
        next_number += 1

    return f"FAC-{today}-{next_number:04d}"
