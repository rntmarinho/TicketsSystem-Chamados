"""TMS: controle de frota (documentos, manutencoes, abastecimentos, medidor)

Revision ID: 0024_tms_frota
Revises: 0023_tms_modulo
Create Date: 2026-09-22

Os vencimentos de documento saem de tres colunas fixas do veiculo pra uma
tabela propria (cada operacao tem um conjunto diferente de documentos), e o
veiculo ganha situacao operacional, medidor (km ou horimetro) e proxima
revisao. Tambem entram manutencoes e abastecimentos, que alimentam custo por
km/hora e consumo medio. Ver TMS.md, secao "Controle de frota".
"""
from alembic import op
import sqlalchemy as sa

revision = "0024_tms_frota"
down_revision = "0023_tms_modulo"
branch_labels = None
depends_on = None


def _enum(name, *values):
    return sa.Enum(*values, name=name, native_enum=False)


def upgrade() -> None:
    op.add_column("tms_veiculos", sa.Column(
        "situacao_operacional", _enum("tms_veiculo_situacao", "DISPONIVEL", "EM_VIAGEM", "MANUTENCAO", "PARADO", "INATIVO"),
        nullable=False, server_default="DISPONIVEL"))
    op.create_index("ix_tms_veiculos_situacao_operacional", "tms_veiculos", ["situacao_operacional"])
    op.add_column("tms_veiculos", sa.Column("tipo_medidor", _enum("tms_tipo_medidor", "KM", "HORIMETRO"),
                                            nullable=False, server_default="KM"))
    op.add_column("tms_veiculos", sa.Column("medidor_atual", sa.Numeric(12, 1), nullable=True))
    op.add_column("tms_veiculos", sa.Column("medidor_atualizado_em", sa.DateTime(timezone=True), nullable=True))
    op.add_column("tms_veiculos", sa.Column("proxima_revisao_data", sa.Date(), nullable=True))
    op.add_column("tms_veiculos", sa.Column("proxima_revisao_medidor", sa.Numeric(12, 1), nullable=True))
    op.add_column("tms_veiculos", sa.Column("consumo_referencia", sa.Numeric(8, 2), nullable=True))
    op.add_column("tms_veiculos", sa.Column("motivo_parada", sa.String(255), nullable=True))

    op.create_table(
        "tms_veiculo_documentos",
        sa.Column("id", sa.String(36), primary_key=True),
        sa.Column("veiculo_id", sa.String(36), sa.ForeignKey("tms_veiculos.id", ondelete="CASCADE"), nullable=False, index=True),
        sa.Column("tipo", sa.String(60), nullable=False),
        sa.Column("numero", sa.String(60), nullable=True),
        sa.Column("emissao", sa.Date(), nullable=True),
        sa.Column("validade", sa.Date(), nullable=True, index=True),
        sa.Column("emissor", sa.String(120), nullable=True),
        sa.Column("valor", sa.Numeric(12, 2), nullable=True),
        sa.Column("alerta_dias", sa.Integer(), nullable=True),
        sa.Column("observacao", sa.Text(), nullable=True),
        sa.Column("created_by", sa.Integer(), sa.ForeignKey("tbl_users.id", ondelete="SET NULL"), nullable=True),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False),
        sa.Column("updated_at", sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False),
    )

    # Os vencimentos que já estavam nas colunas fixas viram documentos.
    for coluna, tipo in (("vencimento_licenciamento", "Licenciamento (CRLV)"),
                         ("vencimento_tacografo", "Tacógrafo"),
                         ("vencimento_seguro", "Seguro")):
        op.execute(sa.text(f"""
            INSERT INTO tms_veiculo_documentos (id, veiculo_id, tipo, validade, created_at, updated_at)
            SELECT md5(random()::text || clock_timestamp()::text)::uuid::text, id, :tipo, {coluna}, now(), now()
            FROM tms_veiculos WHERE {coluna} IS NOT NULL
        """).bindparams(tipo=tipo))
    op.drop_column("tms_veiculos", "vencimento_licenciamento")
    op.drop_column("tms_veiculos", "vencimento_tacografo")
    op.drop_column("tms_veiculos", "vencimento_seguro")

    op.create_table(
        "tms_veiculo_manutencoes",
        sa.Column("id", sa.String(36), primary_key=True),
        sa.Column("veiculo_id", sa.String(36), sa.ForeignKey("tms_veiculos.id", ondelete="CASCADE"), nullable=False, index=True),
        sa.Column("tipo", _enum("tms_manutencao_tipo", "PREVENTIVA", "CORRETIVA", "REVISAO", "PNEU", "SINISTRO", "MELHORIA", "OUTRO"),
                  nullable=False, server_default="PREVENTIVA"),
        sa.Column("status", _enum("tms_manutencao_status", "PLANEJADA", "EM_EXECUCAO", "CONCLUIDA", "CANCELADA"),
                  nullable=False, server_default="PLANEJADA", index=True),
        sa.Column("descricao", sa.Text(), nullable=False),
        sa.Column("fornecedor", sa.String(150), nullable=True),
        sa.Column("data_prevista", sa.Date(), nullable=True, index=True),
        sa.Column("data_inicio", sa.Date(), nullable=True),
        sa.Column("data_conclusao", sa.Date(), nullable=True, index=True),
        sa.Column("medidor", sa.Numeric(12, 1), nullable=True),
        sa.Column("custo_pecas", sa.Numeric(12, 2), nullable=True),
        sa.Column("custo_servico", sa.Numeric(12, 2), nullable=True),
        sa.Column("nota_fiscal", sa.String(60), nullable=True),
        sa.Column("proxima_revisao_data", sa.Date(), nullable=True),
        sa.Column("proxima_revisao_medidor", sa.Numeric(12, 1), nullable=True),
        sa.Column("observacao", sa.Text(), nullable=True),
        sa.Column("created_by", sa.Integer(), sa.ForeignKey("tbl_users.id", ondelete="SET NULL"), nullable=True),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False),
        sa.Column("updated_at", sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False),
    )

    op.create_table(
        "tms_veiculo_abastecimentos",
        sa.Column("id", sa.String(36), primary_key=True),
        sa.Column("veiculo_id", sa.String(36), sa.ForeignKey("tms_veiculos.id", ondelete="CASCADE"), nullable=False, index=True),
        sa.Column("data", sa.DateTime(timezone=True), nullable=False, index=True),
        sa.Column("medidor", sa.Numeric(12, 1), nullable=True),
        sa.Column("litros", sa.Numeric(10, 2), nullable=False),
        sa.Column("valor_litro", sa.Numeric(10, 3), nullable=True),
        sa.Column("valor_total", sa.Numeric(12, 2), nullable=False, server_default="0"),
        sa.Column("posto", sa.String(120), nullable=True),
        sa.Column("motorista_id", sa.String(36), sa.ForeignKey("tms_motoristas.id", ondelete="SET NULL"), nullable=True),
        sa.Column("os_id", sa.String(36), sa.ForeignKey("tms_ordens_servico.id", ondelete="SET NULL"), nullable=True),
        sa.Column("tanque_cheio", sa.Boolean(), nullable=False, server_default=sa.true()),
        sa.Column("nota_fiscal", sa.String(60), nullable=True),
        sa.Column("observacao", sa.Text(), nullable=True),
        sa.Column("created_by", sa.Integer(), sa.ForeignKey("tbl_users.id", ondelete="SET NULL"), nullable=True),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False),
    )

    # Arquivos do veículo (CRLV, apólice, nota da manutenção) na mesma tabela
    # de anexos do resto do sistema.
    op.add_column("attachments", sa.Column(
        "veiculo_id", sa.String(36), sa.ForeignKey("tms_veiculos.id", ondelete="CASCADE"), nullable=True))
    op.create_index("ix_attachments_veiculo_id", "attachments", ["veiculo_id"])


def downgrade() -> None:
    op.drop_index("ix_attachments_veiculo_id", table_name="attachments")
    op.drop_column("attachments", "veiculo_id")
    op.drop_table("tms_veiculo_abastecimentos")
    op.drop_table("tms_veiculo_manutencoes")

    op.add_column("tms_veiculos", sa.Column("vencimento_licenciamento", sa.Date(), nullable=True))
    op.add_column("tms_veiculos", sa.Column("vencimento_tacografo", sa.Date(), nullable=True))
    op.add_column("tms_veiculos", sa.Column("vencimento_seguro", sa.Date(), nullable=True))
    for coluna, tipo in (("vencimento_licenciamento", "Licenciamento (CRLV)"),
                         ("vencimento_tacografo", "Tacógrafo"),
                         ("vencimento_seguro", "Seguro")):
        op.execute(sa.text(f"""
            UPDATE tms_veiculos v SET {coluna} = d.validade
            FROM tms_veiculo_documentos d WHERE d.veiculo_id = v.id AND d.tipo = :tipo
        """).bindparams(tipo=tipo))
    op.drop_table("tms_veiculo_documentos")

    op.drop_index("ix_tms_veiculos_situacao_operacional", table_name="tms_veiculos")
    for coluna in ("motivo_parada", "consumo_referencia", "proxima_revisao_medidor", "proxima_revisao_data",
                   "medidor_atualizado_em", "medidor_atual", "tipo_medidor", "situacao_operacional"):
        op.drop_column("tms_veiculos", coluna)
