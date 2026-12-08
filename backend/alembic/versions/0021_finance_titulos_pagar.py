"""
Revision ID: 0021_finance_titulos_pagar
Revises: 0020_finance_aprovadores_nivel
Create Date: 2026-09-30

Programação de Pagamento — espelho de título a pagar (E501TCP), portado
do módulo já validado do sistema APPCNS (consominas-gestao).
"""
from alembic import op
import sqlalchemy as sa

revision = "0021_finance_titulos_pagar"
down_revision = "0020_finance_aprovadores_nivel"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.create_table(
        "finance_titulos_pagar",
        sa.Column("id", sa.String(36), primary_key=True),
        sa.Column("num_tit", sa.String(20), nullable=False),
        sa.Column("cod_fil", sa.String(10), nullable=False),
        sa.Column("cod_for", sa.String(20), nullable=False),
        sa.Column("fornecedor_nome", sa.String(200), nullable=True),
        sa.Column("tipo", sa.String(10), nullable=False),
        sa.Column("situacao", sa.String(10), nullable=False),
        sa.Column("pago", sa.Boolean(), nullable=False),
        sa.Column("data_emissao", sa.DateTime(timezone=True), nullable=False),
        sa.Column("vencimento_original", sa.DateTime(timezone=True), nullable=True),
        sa.Column("vencimento_programado", sa.DateTime(timezone=True), nullable=True),
        sa.Column("valor_original", sa.Numeric(14, 2), nullable=False),
        sa.Column("valor_aberto", sa.Numeric(14, 2), nullable=False),
        sa.Column("data_pagamento", sa.DateTime(timezone=True), nullable=True),
        sa.Column("cod_ccu", sa.String(20), nullable=True),
        sa.Column("ccu_nome", sa.String(200), nullable=True),
        sa.Column("num_ocp", sa.String(20), nullable=True),
        sa.Column("fil_ocp", sa.String(10), nullable=True),
        sa.Column("num_nfc", sa.String(20), nullable=True),
        sa.Column("descricao", sa.Text(), nullable=True),
        sa.Column("lancado_por_cod", sa.String(20), nullable=True),
        sa.Column("data_lancamento", sa.DateTime(timezone=True), nullable=True),
        sa.Column("codigo_barras_boleto", sa.String(44), nullable=True),
        sa.Column("banco_favorecido", sa.String(3), nullable=True),
        sa.Column("agencia_favorecido", sa.String(10), nullable=True),
        sa.Column("conta_favorecido", sa.String(20), nullable=True),
        sa.Column("dac_favorecido", sa.String(2), nullable=True),
        sa.Column("tipo_conta_favorecido", sa.String(5), nullable=True),
        sa.Column("chave_pix", sa.String(140), nullable=True),
        sa.Column("tipo_chave_pix", sa.String(5), nullable=True),
        sa.Column("documento_favorecido", sa.String(14), nullable=True),
        sa.Column("atualizado_em", sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False),
        sa.UniqueConstraint(
            "num_tit", "cod_fil", "cod_for", "tipo", "data_emissao",
            name="uq_finance_titulo_pagar",
        ),
    )
    op.create_index("ix_finance_titulos_pagar_cod_for", "finance_titulos_pagar", ["cod_for"])
    op.create_index("ix_finance_titulos_pagar_pago", "finance_titulos_pagar", ["pago"])
    op.create_index("ix_finance_titulos_pagar_num_ocp", "finance_titulos_pagar", ["num_ocp"])


def downgrade() -> None:
    op.drop_index("ix_finance_titulos_pagar_num_ocp", table_name="finance_titulos_pagar")
    op.drop_index("ix_finance_titulos_pagar_pago", table_name="finance_titulos_pagar")
    op.drop_index("ix_finance_titulos_pagar_cod_for", table_name="finance_titulos_pagar")
    op.drop_table("finance_titulos_pagar")
