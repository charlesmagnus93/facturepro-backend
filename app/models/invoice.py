from datetime import date, datetime

from sqlalchemy import (
    Column,
    Date,
    Integer,
    String,
    Float,
    DateTime,
    ForeignKey,
    Enum,
    Numeric,
    UniqueConstraint,
)

from sqlalchemy.orm import relationship

from app.db.database import Base

from app.enums.invoice_status import InvoiceStatus


class Invoice(Base):
    __tablename__ = "invoices"

    # La numérotation est propre à chaque compte, pas à toute la base.
    __table_args__ = (
        UniqueConstraint(
            "user_id", "invoice_number", name="uq_invoices_user_id_invoice_number"
        ),
    )

    id = Column(Integer, primary_key=True, index=True)

    invoice_number = Column(String, nullable=False)

    total_amount = Column(Float, default=0)

    status = Column(Enum(InvoiceStatus), default=InvoiceStatus.PENDING, nullable=False)

    created_at = Column(DateTime, default=datetime.utcnow)

    # Date portée sur la facture, qui peut avoir été émise avant sa saisie ici.
    issue_date = Column(Date, default=date.today, nullable=False)

    due_date = Column(Date, nullable=True)

    client_id = Column(Integer, ForeignKey("clients.id"), nullable=False)

    user_id = Column(Integer, ForeignKey("users.id"), nullable=False)

    # Somme des versements, recalculée à chaque ajout ou retrait.
    amount_paid = Column(Float, default=0)

    paid_at = Column(DateTime, nullable=True)

    client = relationship("Client")

    owner = relationship("User")

    items = relationship("InvoiceItem", back_populates="invoice", cascade="all, delete")

    payments = relationship(
        "Payment",
        back_populates="invoice",
        cascade="all, delete-orphan",
        order_by="[Payment.paid_on, Payment.id]",
    )

    @property
    def remaining(self) -> float:
        return round((self.total_amount or 0) - (self.amount_paid or 0), 2)

    @property
    def days_late(self) -> int:
        """Jours écoulés depuis l'échéance, 0 si rien n'est en retard."""
        if (
            self.due_date is None
            or self.remaining <= 0
            or self.status == InvoiceStatus.CANCELLED
        ):
            return 0
        return max(0, (date.today() - self.due_date).days)
