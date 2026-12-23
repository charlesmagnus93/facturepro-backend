class NotFoundError(Exception):
    """La ressource n'existe pas ou n'appartient pas à l'utilisateur."""


class InvalidPaymentError(Exception):
    """Le paiement demandé n'est pas acceptable pour cette facture."""


class InvalidCancellationError(Exception):
    """La facture ne peut pas être annulée dans son état actuel."""


class InvalidDueDateError(Exception):
    """L'échéance demandée ne convient pas à cette facture."""


class DuplicateInvoiceNumberError(Exception):
    """Le compte a déjà une facture portant ce numéro."""


class ClientHasInvoicesError(Exception):
    """Le client est lié à des factures et ne peut pas être supprimé."""
