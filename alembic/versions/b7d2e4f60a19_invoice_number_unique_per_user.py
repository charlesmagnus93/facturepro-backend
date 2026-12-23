"""invoice number unique per user

Revision ID: b7d2e4f60a19
Revises: a1b2c3d4e5f6
Create Date: 2026-12-23 19:00:00.000000

"""
from typing import Sequence, Union

from alembic import op


revision: str = 'b7d2e4f60a19'
down_revision: Union[str, None] = 'a1b2c3d4e5f6'
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    op.drop_constraint('invoices_invoice_number_key', 'invoices', type_='unique')
    op.create_unique_constraint(
        'uq_invoices_user_id_invoice_number', 'invoices', ['user_id', 'invoice_number']
    )


def downgrade() -> None:
    # Échoue si deux comptes ont déjà utilisé le même numéro.
    op.drop_constraint('uq_invoices_user_id_invoice_number', 'invoices', type_='unique')
    op.create_unique_constraint(
        'invoices_invoice_number_key', 'invoices', ['invoice_number']
    )
