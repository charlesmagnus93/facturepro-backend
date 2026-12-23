from sqlalchemy import func

from sqlalchemy.orm import Session

from app.models.user import User

from app.utils.phone import phone_variants


def get_user_by_phone(db: Session, phone: str):
    """Retrouve le compte, que le numéro soit écrit avec des espaces ou l'indicatif."""

    exact = db.query(User).filter(User.phone == phone).first()

    if exact:
        return exact

    digits = func.regexp_replace(User.phone, r"\D", "", "g")

    return (
        db.query(User)
        .filter(digits.in_(phone_variants(phone)))
        .order_by(User.id)
        .first()
    )


def get_user_by_id(db: Session, user_id: int):
    return db.query(User).filter(User.id == user_id).first()


def create_user(
    db: Session,
    phone: str,
    hashed_password: str,
    full_name: str,
    email: str | None = None,
):

    user = User(
        phone=phone, email=email, hashed_password=hashed_password, full_name=full_name
    )

    db.add(user)
    db.commit()
    db.refresh(user)

    return user
