from datetime import date
from typing import List, Optional

from pydantic import BaseModel, Field, field_validator, model_validator

from app.enums.invoice_status import InvoiceStatus
from app.enums.payment_method import PaymentMethod


class InvoiceItemCreate(BaseModel):
    description: str

    quantity: int

    unit_price: float


class InvoiceCreate(BaseModel):
    client_id: int

    items: List[InvoiceItemCreate]

    # Numéro d'une facture déjà émise ailleurs ; sinon FacturePro le génère.
    invoice_number: Optional[str] = Field(default=None, min_length=1, max_length=50)

    issue_date: Optional[date] = None

    due_date: Optional[date] = None

    @model_validator(mode="after")
    def due_date_follows_issue_date(self):
        if self.due_date and self.due_date < (self.issue_date or date.today()):
            raise ValueError("L'échéance ne peut pas précéder la date de la facture.")
        return self


class InvoiceClient(BaseModel):
    id: int

    name: str

    phone: Optional[str]

    class Config:
        from_attributes = True


class InvoiceItemResponse(BaseModel):
    id: int

    description: str

    quantity: int

    unit_price: float

    total_price: float

    class Config:
        from_attributes = True


class PaymentResponse(BaseModel):
    id: int

    amount: float

    paid_on: date

    method: Optional[PaymentMethod]

    class Config:
        from_attributes = True


class InvoiceResponse(BaseModel):
    id: int

    invoice_number: str

    total_amount: float

    amount_paid: Optional[float]

    remaining: float

    status: InvoiceStatus

    issue_date: date

    due_date: Optional[date]

    days_late: int

    client: InvoiceClient

    items: List[InvoiceItemResponse]

    payments: List[PaymentResponse]

    class Config:
        from_attributes = True


class InvoiceDueDate(BaseModel):
    # Obligatoire mais peut valoir null, pour retirer l'échéance.
    due_date: Optional[date]


class InvoicePayment(BaseModel):
    amount: float = Field(gt=0, allow_inf_nan=False)

    paid_on: Optional[date] = None

    method: Optional[PaymentMethod] = None

    @field_validator("paid_on")
    @classmethod
    def paid_on_is_not_in_the_future(cls, value):
        if value and value > date.today():
            raise ValueError("La date du versement ne peut pas être dans le futur.")
        return value
