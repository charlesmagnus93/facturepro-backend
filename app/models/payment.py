from datetime import date, datetime

from sqlalchemy import Column, Date, DateTime, Float, ForeignKey, Integer, String

from sqlalchemy.orm import relationship

from app.db.database import Base


class Payment(Base):
    __tablename__ = "payments"

    id = Column(Integer, primary_key=True, index=True)

    amount = Column(Float, nullable=False)

    paid_on = Column(Date, default=date.today, nullable=False)

    # Vide pour les versements antérieurs à l'historique.
    method = Column(String, nullable=True)

    created_at = Column(DateTime, default=datetime.utcnow)

    invoice_id = Column(Integer, ForeignKey("invoices.id"), index=True, nullable=False)

    invoice = relationship("Invoice", back_populates="payments")
