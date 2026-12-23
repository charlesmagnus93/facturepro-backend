"""Remplit un compte de démonstration avec des données fictives.

    python -m app.scripts.demo --whatsapp "90 00 00 00"

Relancer la commande remet ce compte à neuf ; les autres comptes ne sont pas touchés.
"""

import argparse
from datetime import date, timedelta

from sqlalchemy.orm import Session

from app.core.security import hash_password
from app.db.database import SessionLocal
from app.enums.payment_method import PaymentMethod
from app.models.client import Client
from app.models.invoice import Invoice
from app.models.user import User
from app.repositories.client_repository import create_client
from app.repositories.user_repository import create_user, get_user_by_phone
from app.schemas.client import ClientCreate
from app.schemas.invoice import InvoiceCreate, InvoiceItemCreate, InvoicePayment
from app.services.invoice_service import (
    cancel_invoice,
    create_new_invoice,
    register_invoice_payment,
)

# Aucun numéro du Togo ne commence par 1 : ce compte ne peut gêner personne.
DEMO_PHONE = "11111111"
DEMO_PASSWORD = "demo2027"
DEMO_NAME = "Compte de démonstration"

COMPANY = {
    "company_name": "Imprimerie Exemple",
    "company_phone": "22 00 00 00",
    "company_address": "Quartier Exemple, Lomé",
    "company_nif": "0000000000",
    "company_rccm": "TG-LOM-EXEMPLE",
}

CASH, MIXX, FLOOZ, TRANSFER = (
    PaymentMethod.CASH,
    PaymentMethod.MIXX,
    PaymentMethod.FLOOZ,
    PaymentMethod.TRANSFER,
)

# Client sans numéro : montre le bouton « Ajouter un numéro ».
WITHOUT_PHONE = "Hôtel Bellevue"

# Client, numéro, article, quantité, prix, jours depuis l'émission,
# jours avant l'échéance (négatif : en retard), versements (montant, il y a n jours, moyen).
INVOICES = [
    ("Pharmacie du Marché", "041", "Sachets imprimés", 2000, 90, 330, -300, [(180000, 310, MIXX)]),
    ("Boutique Ama", "046", "Cartes de visite", 500, 150, 285, -255, [(75000, 262, CASH)]),
    ("Cabinet Conseil Plus", "052", "Rapports reliés", 40, 4800, 230, -200, [(192000, 205, TRANSFER)]),
    ("École La Réussite", "058", "Cahiers de texte", 300, 700, 180, -150, [(110000, 165, FLOOZ), (100000, 135, FLOOZ)]),
    ("Boutique Ama", "063", "Affiches A3", 120, 900, 130, -100, [(108000, 104, CASH)]),
    ("École La Réussite", "071", "Carnets de reçus", 60, 2500, 95, -65, [(50000, 72, FLOOZ)]),
    (WITHOUT_PHONE, "074", "Dépliants A5", 3000, 75, 80, -50, []),
    ("Cabinet Conseil Plus", "077", "Chemises à rabats", 200, 650, 60, -30, [(130000, 40, TRANSFER)]),
    ("Boutique Ama", "081", "Banderole 3 m", 2, 22500, 45, -15, []),
    ("Église de la Grâce", "085", "Programmes de culte", 400, 200, 20, -3, [(30000, 5, CASH)]),
    ("Pharmacie du Marché", "088", "Étiquettes adhésives", 1500, 60, 10, 20, []),
    ("École La Réussite", "090", "Bulletins scolaires", 800, 125, 5, 25, []),
]

CANCELLED = (WITHOUT_PHONE, "092", "Menus plastifiés", 50, 900, 4, 26, [])


def reset_demo_account(db: Session) -> User:
    """Supprime l'ancien compte de démonstration et en crée un vide."""

    old = get_user_by_phone(db, DEMO_PHONE)

    if old:

        if old.full_name != DEMO_NAME:
            raise SystemExit(f"Le numéro {DEMO_PHONE} appartient à un autre compte : rien n'a été modifié.")

        for invoice in db.query(Invoice).filter(Invoice.user_id == old.id):
            db.delete(invoice)

        db.flush()
        db.delete(old)
        db.commit()

    user = create_user(db, DEMO_PHONE, hash_password(DEMO_PASSWORD), DEMO_NAME)

    for field, value in COMPANY.items():
        setattr(user, field, value)

    db.commit()

    return user


def add_invoice(db: Session, user: User, clients: dict[str, Client], row: tuple) -> Invoice:

    name, number, description, quantity, price, age, due_in, payments = row
    today = date.today()

    invoice = create_new_invoice(
        db,
        user.id,
        InvoiceCreate(
            client_id=clients[name].id,
            invoice_number=f"EX-{number}",
            issue_date=today - timedelta(days=age),
            due_date=today + timedelta(days=due_in),
            items=[
                InvoiceItemCreate(description=description, quantity=quantity, unit_price=price)
            ],
        ),
    )

    for amount, days_ago, method in payments:
        register_invoice_payment(
            db,
            invoice.id,
            user.id,
            InvoicePayment(
                amount=amount, paid_on=today - timedelta(days=days_ago), method=method
            ),
        )

    return invoice


def fill_demo_account(db: Session, whatsapp: str | None = None):

    user = reset_demo_account(db)

    clients = {
        name: create_client(
            db,
            user.id,
            ClientCreate(name=name, phone=None if name == WITHOUT_PHONE else whatsapp),
        )
        for name in dict.fromkeys(row[0] for row in INVOICES)
    }

    for row in INVOICES:
        add_invoice(db, user, clients, row)

    cancel_invoice(db, add_invoice(db, user, clients, CANCELLED).id, user.id)


def main():

    parser = argparse.ArgumentParser(description="Remplit le compte de démonstration.")
    parser.add_argument(
        "--whatsapp",
        help="votre propre numéro, donné à tous les clients fictifs : "
        "les relances d'essai s'ouvrent alors vers vous",
    )
    whatsapp = parser.parse_args().whatsapp

    with SessionLocal() as db:
        fill_demo_account(db, whatsapp)

    print("Compte de démonstration prêt.")
    print(f"Téléphone : {DEMO_PHONE}")
    print(f"Mot de passe : {DEMO_PASSWORD}")

    if not whatsapp:
        print("Les clients n'ont pas de numéro : ajoutez --whatsapp pour essayer les relances.")


if __name__ == "__main__":
    main()
