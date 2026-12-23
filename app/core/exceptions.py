class NotFoundError(Exception):
    """La ressource n'existe pas ou n'appartient pas à l'utilisateur."""


class InvalidPaymentError(Exception):
    """Le paiement demandé n'est pas acceptable pour cette facture."""


class ClientHasInvoicesError(Exception):
    """Le client est lié à des factures et ne peut pas être supprimé."""
