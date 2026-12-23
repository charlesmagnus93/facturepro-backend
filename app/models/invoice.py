from datetime import datetime

from sqlalchemy import (
    Column,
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

    client_id = Column(Integer, ForeignKey("clients.id"), nullable=False)

    user_id = Column(Integer, ForeignKey("users.id"), nullable=False)

    amount_paid = Column(Float, default=0)

    paid_at = Column(DateTime, nullable=True)

    client = relationship("Client")

    owner = relationship("User")

    items = relationship("InvoiceItem", back_populates="invoice", cascade="all, delete")
