"""Patrimônio: filiais do Senior + endereço/coordenadas em Local

Revision ID: 0019_patrimonio_filiais_senior
Revises: 0018_patrimonio_senior
Create Date: 2026-09-24

pat_listas ganha endereco (FILIAL e LOCAL), codigo_senior (casamento com
E070FIL.CODFIL) e senior_synced_at (mesma convenção de pat_bens — trava
edição de item vindo do Senior).
"""
from alembic import op
import sqlalchemy as sa

revision = "0019_patrimonio_filiais_senior"
down_revision = "0018_patrimonio_senior"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.add_column("pat_listas", sa.Column("endereco", sa.Text(), nullable=True))
    op.add_column("pat_listas", sa.Column("codigo_senior", sa.String(20), nullable=True))
    op.add_column("pat_listas", sa.Column("senior_synced_at", sa.DateTime(timezone=True), nullable=True))
    op.create_index("ix_pat_listas_codigo_senior", "pat_listas", ["codigo_senior"])


def downgrade() -> None:
    op.drop_index("ix_pat_listas_codigo_senior", table_name="pat_listas")
    op.drop_column("pat_listas", "senior_synced_at")
    op.drop_column("pat_listas", "codigo_senior")
    op.drop_column("pat_listas", "endereco")
