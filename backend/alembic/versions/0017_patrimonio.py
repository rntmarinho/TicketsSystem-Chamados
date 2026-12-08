"""Almoxarifado e Patrimônio: gestão patrimonial

Revision ID: 0017_patrimonio
Revises: 0016_ats_bloco_b_publico
Create Date: 2026-09-24

Cria pat_listas, pat_bens, pat_historico, pat_licencas, pat_licenca_bens e
as colunas attachments.bem_id/bem_tipo_anexo (fotos, NF e anexos do bem).
"""
from alembic import op
import sqlalchemy as sa

revision = "0017_patrimonio"
down_revision = "0016_ats_bloco_b_publico"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.create_table(
        "pat_listas",
        sa.Column("id", sa.Integer(), primary_key=True),
        sa.Column("tipo", sa.String(20), nullable=False),
        sa.Column("nome", sa.String(120), nullable=False),
        sa.Column("parent_id", sa.Integer(), sa.ForeignKey("pat_listas.id"), nullable=True),
        sa.Column("latitude", sa.Numeric(9, 6), nullable=True),
        sa.Column("longitude", sa.Numeric(9, 6), nullable=True),
        sa.Column("ativo", sa.Boolean(), nullable=False, server_default=sa.true()),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False),
    )
    op.create_index("ix_pat_listas_tipo", "pat_listas", ["tipo"])
    op.create_index("ix_pat_listas_parent_id", "pat_listas", ["parent_id"])

    lista_fk = lambda: sa.ForeignKey("pat_listas.id")  # noqa: E731
    op.create_table(
        "pat_bens",
        sa.Column("id", sa.Integer(), primary_key=True),
        sa.Column("descricao", sa.String(200), nullable=False),
        sa.Column("tag", sa.String(60), nullable=True, unique=True),
        sa.Column("numero_serie", sa.String(120), nullable=True),
        sa.Column("id_erp_senior", sa.String(60), nullable=True),
        sa.Column("categoria_id", sa.Integer(), lista_fk(), nullable=True),
        sa.Column("marca_id", sa.Integer(), lista_fk(), nullable=True),
        sa.Column("modelo_id", sa.Integer(), lista_fk(), nullable=True),
        sa.Column("tipo_tec_id", sa.Integer(), lista_fk(), nullable=True),
        sa.Column("subtipo_tec_id", sa.Integer(), lista_fk(), nullable=True),
        sa.Column("situacao_id", sa.Integer(), lista_fk(), nullable=True),
        sa.Column("filial_id", sa.Integer(), lista_fk(), nullable=True),
        sa.Column("local_id", sa.Integer(), lista_fk(), nullable=True),
        sa.Column("centro_custo", sa.String(20), nullable=True),
        sa.Column("responsavel_id", sa.Integer(), sa.ForeignKey("tbl_users.id"), nullable=True),
        sa.Column("ativo", sa.Boolean(), nullable=False, server_default=sa.true()),
        sa.Column("parent_id", sa.Integer(), sa.ForeignKey("pat_bens.id", ondelete="SET NULL"), nullable=True),
        sa.Column("especificacao", sa.Text(), nullable=True),
        sa.Column("dados_adicionais", sa.JSON(), nullable=True),
        sa.Column("observacao", sa.Text(), nullable=True),
        sa.Column("aquisicao_data", sa.Date(), nullable=True),
        sa.Column("aquisicao_valor", sa.Numeric(14, 2), nullable=True),
        sa.Column("aquisicao_fornecedor", sa.String(200), nullable=True),
        sa.Column("aquisicao_nf", sa.String(60), nullable=True),
        sa.Column("baixa_data", sa.Date(), nullable=True),
        sa.Column("baixa_motivo", sa.Text(), nullable=True),
        sa.Column("baixa_por_id", sa.Integer(), sa.ForeignKey("tbl_users.id"), nullable=True),
        sa.Column("created_by", sa.Integer(), sa.ForeignKey("tbl_users.id"), nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False),
        sa.Column("updated_at", sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False),
    )
    for col in ("numero_serie", "categoria_id", "situacao_id", "filial_id", "local_id",
                "responsavel_id", "ativo", "parent_id"):
        op.create_index(f"ix_pat_bens_{col}", "pat_bens", [col])

    op.create_table(
        "pat_historico",
        sa.Column("id", sa.Integer(), primary_key=True),
        sa.Column("bem_id", sa.Integer(), sa.ForeignKey("pat_bens.id", ondelete="CASCADE"), nullable=False),
        sa.Column("tipo", sa.String(20), nullable=False),
        sa.Column("descricao", sa.Text(), nullable=True),
        sa.Column("detalhes", sa.JSON(), nullable=True),
        sa.Column("custo", sa.Numeric(14, 2), nullable=True),
        sa.Column("data_evento", sa.Date(), nullable=True),
        sa.Column("user_id", sa.Integer(), sa.ForeignKey("tbl_users.id"), nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False),
    )
    op.create_index("ix_pat_historico_bem_id", "pat_historico", ["bem_id"])

    op.create_table(
        "pat_licencas",
        sa.Column("id", sa.Integer(), primary_key=True),
        sa.Column("software", sa.String(200), nullable=False),
        sa.Column("chave_cifrada", sa.Text(), nullable=True),
        sa.Column("qtd_estacoes", sa.Integer(), nullable=True),
        sa.Column("validade", sa.Date(), nullable=True),
        sa.Column("fornecedor", sa.String(200), nullable=True),
        sa.Column("observacao", sa.Text(), nullable=True),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False),
    )
    op.create_table(
        "pat_licenca_bens",
        sa.Column("licenca_id", sa.Integer(), sa.ForeignKey("pat_licencas.id", ondelete="CASCADE"), primary_key=True),
        sa.Column("bem_id", sa.Integer(), sa.ForeignKey("pat_bens.id", ondelete="CASCADE"), primary_key=True),
    )
    op.create_index("ix_pat_licenca_bens_bem_id", "pat_licenca_bens", ["bem_id"])

    op.add_column("attachments", sa.Column("bem_id", sa.Integer(), sa.ForeignKey("pat_bens.id", ondelete="CASCADE"), nullable=True))
    op.add_column("attachments", sa.Column("bem_tipo_anexo", sa.String(20), nullable=True))
    op.create_index("ix_attachments_bem_id", "attachments", ["bem_id"])


def downgrade() -> None:
    op.drop_index("ix_attachments_bem_id", table_name="attachments")
    op.drop_column("attachments", "bem_tipo_anexo")
    op.drop_column("attachments", "bem_id")
    op.drop_table("pat_licenca_bens")
    op.drop_table("pat_licencas")
    op.drop_table("pat_historico")
    op.drop_table("pat_bens")
    op.drop_table("pat_listas")
