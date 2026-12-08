"""
Revision ID: 0022_pagamentos_itau
Revises: 0021_finance_titulos_pagar
Create Date: 2026-09-30

Módulo Pagamentos Itaú / SISPAG (CNAB240) — porta o módulo já validado
do sistema APPCNS (consominas-gestao).
"""
from alembic import op
import sqlalchemy as sa

revision = "0022_pagamentos_itau"
down_revision = "0021_finance_titulos_pagar"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.create_table(
        "pagitau_contas_bancarias",
        sa.Column("id", sa.String(36), primary_key=True),
        sa.Column("apelido", sa.String(100), nullable=False),
        sa.Column("banco", sa.String(3), nullable=False, server_default="341"),
        sa.Column("cnpj", sa.String(14), nullable=False),
        sa.Column("agencia", sa.String(10), nullable=False),
        sa.Column("conta", sa.String(20), nullable=False),
        sa.Column("dac", sa.String(2), nullable=False),
        sa.Column("ativo", sa.Boolean(), nullable=False, server_default=sa.true()),
        sa.Column("criado_em", sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False),
    )

    op.create_table(
        "pagitau_remessas",
        sa.Column("id", sa.String(36), primary_key=True),
        sa.Column("conta_bancaria_id", sa.String(36), sa.ForeignKey("pagitau_contas_bancarias.id"), nullable=False),
        sa.Column("status", sa.String(20), nullable=False, server_default="RASCUNHO"),
        sa.Column("nome_arquivo", sa.String(120), nullable=True),
        sa.Column("conteudo_arquivo", sa.Text(), nullable=True),
        sa.Column("total_registros", sa.Integer(), nullable=False, server_default="0"),
        sa.Column("total_valor", sa.Numeric(16, 2), nullable=False, server_default="0"),
        sa.Column("criado_por_id", sa.Integer(), sa.ForeignKey("tbl_users.id"), nullable=True),
        sa.Column("criado_em", sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False),
        sa.Column("gerado_em", sa.DateTime(timezone=True), nullable=True),
    )
    op.create_index("ix_pagitau_remessas_status", "pagitau_remessas", ["status"])

    op.create_table(
        "pagitau_remessa_itens",
        sa.Column("id", sa.String(36), primary_key=True),
        sa.Column("remessa_id", sa.String(36), sa.ForeignKey("pagitau_remessas.id", ondelete="CASCADE"), nullable=False),
        sa.Column("titulo_id", sa.String(36), sa.ForeignKey("finance_titulos_pagar.id"), nullable=True),
        sa.Column("numero_sequencial", sa.Integer(), nullable=False),
        sa.Column("segmento", sa.String(1), nullable=False),
        sa.Column("forma_pagamento", sa.String(2), nullable=False),
        sa.Column("referencia_empresa", sa.String(20), nullable=False, unique=True),
        sa.Column("favorecido_nome", sa.String(100), nullable=False),
        sa.Column("favorecido_tipo_doc", sa.String(1), nullable=False),
        sa.Column("favorecido_documento", sa.String(14), nullable=False),
        sa.Column("banco_favorecido", sa.String(3), nullable=True),
        sa.Column("agencia_favorecido", sa.String(10), nullable=True),
        sa.Column("conta_favorecido", sa.String(20), nullable=True),
        sa.Column("dac_favorecido", sa.String(2), nullable=True),
        sa.Column("codigo_barras", sa.String(44), nullable=True),
        sa.Column("valor", sa.Numeric(14, 2), nullable=False),
        sa.Column("data_pagamento", sa.DateTime(timezone=True), nullable=False),
        sa.Column("status", sa.String(20), nullable=False, server_default="PENDENTE"),
        sa.Column("nosso_numero", sa.String(20), nullable=True),
        sa.Column("data_efetivacao", sa.DateTime(timezone=True), nullable=True),
        sa.Column("valor_efetivado", sa.Numeric(14, 2), nullable=True),
        sa.Column("ocorrencias", sa.Text(), nullable=True),
    )
    op.create_index("ix_pagitau_remessa_itens_remessa_id", "pagitau_remessa_itens", ["remessa_id"])

    op.create_table(
        "pagitau_retornos",
        sa.Column("id", sa.String(36), primary_key=True),
        sa.Column("remessa_id", sa.String(36), sa.ForeignKey("pagitau_remessas.id", ondelete="SET NULL"), nullable=True),
        sa.Column("nome_arquivo", sa.String(120), nullable=False),
        sa.Column("total_registros", sa.Integer(), nullable=False, server_default="0"),
        sa.Column("total_reconhecidos", sa.Integer(), nullable=False, server_default="0"),
        sa.Column("processado_por_id", sa.Integer(), sa.ForeignKey("tbl_users.id"), nullable=True),
        sa.Column("processado_em", sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False),
    )


def downgrade() -> None:
    op.drop_table("pagitau_retornos")
    op.drop_index("ix_pagitau_remessa_itens_remessa_id", table_name="pagitau_remessa_itens")
    op.drop_table("pagitau_remessa_itens")
    op.drop_index("ix_pagitau_remessas_status", table_name="pagitau_remessas")
    op.drop_table("pagitau_remessas")
    op.drop_table("pagitau_contas_bancarias")
