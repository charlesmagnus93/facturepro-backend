"""invoice dates, company NIF and RCCM

Revision ID: c4e8a1b93d57
Revises: b7d2e4f60a19
Create Date: 2026-12-23 19:20:00.000000

"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa


revision: str = 'c4e8a1b93d57'
down_revision: Union[str, None] = 'b7d2e4f60a19'
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    op.add_column('users', sa.Column('company_nif', sa.String(), nullable=True))
    op.add_column('users', sa.Column('company_rccm', sa.String(), nullable=True))
    op.add_column('invoices', sa.Column('due_date', sa.Date(), nullable=True))
    op.add_column('invoices', sa.Column('issue_date', sa.Date(), nullable=True))
    # Les factures existantes gardent la date affichée jusqu'ici sur leur PDF.
    op.execute("UPDATE invoices SET issue_date = COALESCE(created_at::date, CURRENT_DATE)")
    op.alter_column('invoices', 'issue_date', nullable=False)


def downgrade() -> None:
    op.drop_column('invoices', 'issue_date')
    op.drop_column('invoices', 'due_date')
    op.drop_column('users', 'company_rccm')
    op.drop_column('users', 'company_nif')
