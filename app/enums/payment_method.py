from enum import Enum


class PaymentMethod(str, Enum):
    CASH = "cash"

    MIXX = "mixx"

    FLOOZ = "flooz"

    TRANSFER = "transfer"

    CHEQUE = "cheque"

    OTHER = "other"
