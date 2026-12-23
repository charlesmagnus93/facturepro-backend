"""payment history

Revision ID: d91f3c6e72ab
Revises: c4e8a1b93d57
Create Date: 2026-12-23 20:00:00.000000

"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa


revision: str = 'd91f3c6e72ab'
down_revision: Union[str, None] = 'c4e8a1b93d57'
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    op.create_table(
        'payments',
        sa.Column('id', sa.Integer(), nullable=False),
        sa.Column('amount', sa.Float(), nullable=False),
        sa.Column('paid_on', sa.Date(), nullable=False),
        sa.Column('method', sa.String(), nullable=True),
        sa.Column('created_at', sa.DateTime(), nullable=True),
        sa.Column('invoice_id', sa.Integer(), nullable=False),
        sa.ForeignKeyConstraint(['invoice_id'], ['invoices.id']),
        sa.PrimaryKeyConstraint('id'),
    )
    op.create_index(op.f('ix_payments_id'), 'payments', ['id'])
    op.create_index(op.f('ix_payments_invoice_id'), 'payments', ['invoice_id'])
    # Seul le cumul était gardé : il devient un versement unique par facture.
    # Sa date n'est connue que si la facture est soldée ; sinon, celle de la facture.
    op.execute(
        "INSERT INTO payments (amount, paid_on, created_at, invoice_id) "
        "SELECT amount_paid, COALESCE(paid_at::date, issue_date), now(), id "
        "FROM invoices WHERE amount_paid > 0"
    )


def downgrade() -> None:
    op.drop_table('payments')
