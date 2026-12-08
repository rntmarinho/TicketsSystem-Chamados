"""Patrimônio: vínculo com o Senior (sync E670BEM/E670LOC)

Revision ID: 0018_patrimonio_senior
Revises: 0017_patrimonio
Create Date: 2026-09-24

pat_bens.senior_synced_at: preenchido pelo sync diário do Senior. Bem com
esse campo tem descrição/categoria/plaqueta/série/aquisição/baixa
controlados pelo Senior (travados na tela). Índice em id_erp_senior (chave
de casamento do sync).
"""
from alembic import op
import sqlalchemy as sa

revision = "0018_patrimonio_senior"
down_revision = "0017_patrimonio"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.add_column("pat_bens", sa.Column("senior_synced_at", sa.DateTime(timezone=True), nullable=True))
    op.create_index("ix_pat_bens_id_erp_senior", "pat_bens", ["id_erp_senior"])


def downgrade() -> None:
    op.drop_index("ix_pat_bens_id_erp_senior", table_name="pat_bens")
    op.drop_column("pat_bens", "senior_synced_at")
