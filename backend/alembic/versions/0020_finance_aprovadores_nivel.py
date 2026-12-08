"""
Revision ID: 0020_finance_aprovadores_nivel
Revises: 0019_patrimonio_filiais_senior
Create Date: 2026-09-28

Cadastro mestre de aprovadores de OC por nível/CCU (finance_aprovadores_nivel,
espelho de E068NAP+E068UNA+E068CNA) e de-para de usuários do Senior
(finance_senior_usuarios, espelho de E099USU) — Passo 1 do bloco Financeiro
de TODO_GAPS_APPCNS.md.
"""
from alembic import op
import sqlalchemy as sa

revision = "0020_finance_aprovadores_nivel"
down_revision = "0019_patrimonio_filiais_senior"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.create_table(
        "finance_senior_usuarios",
        sa.Column("codigo_senior", sa.String(20), primary_key=True),
        sa.Column("nome", sa.String(150), nullable=False),
        sa.Column("email", sa.String(150), nullable=False),
        sa.Column("user_id", sa.Integer(), sa.ForeignKey("tbl_users.id"), nullable=True),
        sa.Column("synced_at", sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False),
    )

    op.create_table(
        "finance_aprovadores_nivel",
        sa.Column("id", sa.String(36), primary_key=True),
        sa.Column("centro_custo", sa.String(20), nullable=False),
        sa.Column("nivel", sa.Integer(), nullable=False),
        sa.Column("codigo_senior_usuario", sa.String(20), nullable=False),
        sa.Column("aprovador_id", sa.Integer(), sa.ForeignKey("tbl_users.id"), nullable=True),
        sa.Column("synced_at", sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False),
        sa.UniqueConstraint(
            "centro_custo", "nivel", "codigo_senior_usuario", name="uq_finance_aprovador_nivel"
        ),
    )
    op.create_index(
        "ix_finance_aprovadores_nivel_centro_custo", "finance_aprovadores_nivel", ["centro_custo"]
    )


def downgrade() -> None:
    op.drop_index("ix_finance_aprovadores_nivel_centro_custo", table_name="finance_aprovadores_nivel")
    op.drop_table("finance_aprovadores_nivel")
    op.drop_table("finance_senior_usuarios")
