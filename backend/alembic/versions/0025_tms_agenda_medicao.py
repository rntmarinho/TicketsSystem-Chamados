"""TMS: agenda de uso do veiculo, medicao por contrato e custos fixos da frota

Revision ID: 0025_tms_agenda_medicao
Revises: 0024_tms_frota
Create Date: 2026-09-23

Vem da analise das planilhas de acompanhamento que a operacao mantinha por
fora (pasta "Dores TMS", 23/09/2026):

  - "Visao Geral": quem esta com cada veiculo, dia a dia, mais manutencao,
    lava-jato e reserva -> tms_veiculo_alocacoes (previsto e realizado no
    mesmo registro);
  - "Cronograma de utilizacao veiculos MRN": veiculo x dia, 1 em uso / 0
    manutencao, base de medicao do contrato -> tms_medicoes (com matriz
    congelada no fechamento);
  - "Relacao de Frota": TAG, FIPE, proprietario/locadora, valor de locacao,
    seguro e rastreador -> colunas novas em tms_veiculos (custo fixo mensal,
    que e o que o Financeiro confere contra as faturas);
  - "Condutores ativos": projeto, funcao, e-mail e acessos aos sistemas de
    campo -> colunas novas em tms_motoristas.

PROJETO das planilhas = contrato do modulo (decisao do Gabriel, 23/09/2026).
"""
from alembic import op
import sqlalchemy as sa

revision = "0025_tms_agenda_medicao"
down_revision = "0024_tms_frota"
branch_labels = None
depends_on = None


def _enum(name, *values):
    return sa.Enum(*values, name=name, native_enum=False)


def upgrade() -> None:
    # ── Veículo: projeto/contrato, identificação e custos fixos ──
    op.add_column("tms_veiculos", sa.Column(
        "contrato_id", sa.String(36), sa.ForeignKey("tms_contratos.id", ondelete="SET NULL"), nullable=True))
    op.create_index("ix_tms_veiculos_contrato_id", "tms_veiculos", ["contrato_id"])
    for coluna, tipo in (
        ("tag", sa.String(20)),
        ("valor_fipe", sa.Numeric(12, 2)),
        ("coordenador", sa.String(120)),
        ("proprietario", sa.String(120)),
        ("locacao_inicio", sa.Date()),
        ("locacao_fim", sa.Date()),
        ("valor_locacao_mensal", sa.Numeric(12, 2)),
        ("seguro_tipo", sa.String(60)),
        ("seguro_valor_mensal", sa.Numeric(12, 2)),
        ("rastreador_fornecedor", sa.String(60)),
        ("rastreador_codigo", sa.String(40)),
        ("rastreador_situacao", sa.String(30)),
        ("rastreador_valor_mensal", sa.Numeric(10, 2)),
    ):
        op.add_column("tms_veiculos", sa.Column(coluna, tipo, nullable=True))

    # ── Condutor: projeto, função, contato e acessos externos ──
    op.add_column("tms_motoristas", sa.Column(
        "contrato_id", sa.String(36), sa.ForeignKey("tms_contratos.id", ondelete="SET NULL"), nullable=True))
    op.create_index("ix_tms_motoristas_contrato_id", "tms_motoristas", ["contrato_id"])
    op.add_column("tms_motoristas", sa.Column("email", sa.String(200), nullable=True))
    op.add_column("tms_motoristas", sa.Column("funcao", sa.String(120), nullable=True))
    for coluna in ("acesso_telemetria", "acesso_gestao_frota", "acesso_cartao_combustivel"):
        op.add_column("tms_motoristas", sa.Column(coluna, sa.Boolean(), nullable=False, server_default=sa.false()))
    op.add_column("tms_motoristas", sa.Column("data_desligamento", sa.Date(), nullable=True))

    op.create_table(
        "tms_veiculo_alocacoes",
        sa.Column("id", sa.String(36), primary_key=True),
        sa.Column("veiculo_id", sa.String(36), sa.ForeignKey("tms_veiculos.id", ondelete="CASCADE"), nullable=False, index=True),
        sa.Column("contrato_id", sa.String(36), sa.ForeignKey("tms_contratos.id", ondelete="SET NULL"), nullable=True, index=True),
        sa.Column("motorista_id", sa.String(36), sa.ForeignKey("tms_motoristas.id", ondelete="SET NULL"), nullable=True, index=True),
        sa.Column("responsavel", sa.String(120), nullable=True),
        sa.Column("tipo", _enum("tms_alocacao_tipo", "USO", "MANUTENCAO", "LAVAGEM", "BLOQUEIO"),
                  nullable=False, server_default="USO"),
        sa.Column("status", _enum("tms_alocacao_status", "PREVISTA", "CONFIRMADA", "REALIZADA", "CANCELADA"),
                  nullable=False, server_default="PREVISTA", index=True),
        sa.Column("data_inicio", sa.Date(), nullable=False, index=True),
        sa.Column("data_fim", sa.Date(), nullable=True, index=True),
        sa.Column("destino", sa.String(150), nullable=True),
        sa.Column("medidor_saida", sa.Numeric(12, 1), nullable=True),
        sa.Column("medidor_retorno", sa.Numeric(12, 1), nullable=True),
        sa.Column("observacao", sa.Text(), nullable=True),
        sa.Column("manutencao_id", sa.String(36), sa.ForeignKey("tms_veiculo_manutencoes.id", ondelete="CASCADE"), nullable=True),
        sa.Column("created_by", sa.Integer(), sa.ForeignKey("tbl_users.id", ondelete="SET NULL"), nullable=True),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False),
        sa.Column("updated_at", sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False),
    )

    op.create_table(
        "tms_medicoes",
        sa.Column("id", sa.String(36), primary_key=True),
        sa.Column("contrato_id", sa.String(36), sa.ForeignKey("tms_contratos.id", ondelete="CASCADE"), nullable=False, index=True),
        sa.Column("competencia", sa.String(7), nullable=False, index=True),
        sa.Column("status", _enum("tms_medicao_status", "ABERTA", "FECHADA"), nullable=False, server_default="ABERTA", index=True),
        sa.Column("dias_uso", sa.Integer(), nullable=False, server_default="0"),
        sa.Column("dias_indisponivel", sa.Integer(), nullable=False, server_default="0"),
        sa.Column("veiculos", sa.Integer(), nullable=False, server_default="0"),
        sa.Column("valor_apurado", sa.Numeric(14, 2), nullable=True),
        sa.Column("matriz_json", sa.Text(), nullable=True),
        sa.Column("observacao", sa.Text(), nullable=True),
        sa.Column("fechada_por", sa.Integer(), sa.ForeignKey("tbl_users.id", ondelete="SET NULL"), nullable=True),
        sa.Column("fechada_em", sa.DateTime(timezone=True), nullable=True),
        sa.Column("created_by", sa.Integer(), sa.ForeignKey("tbl_users.id", ondelete="SET NULL"), nullable=True),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False),
        sa.Column("updated_at", sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False),
        sa.UniqueConstraint("contrato_id", "competencia", name="uq_tms_medicao_contrato_competencia"),
    )


def downgrade() -> None:
    op.drop_table("tms_medicoes")
    op.drop_table("tms_veiculo_alocacoes")

    op.drop_column("tms_motoristas", "data_desligamento")
    for coluna in ("acesso_cartao_combustivel", "acesso_gestao_frota", "acesso_telemetria", "funcao", "email"):
        op.drop_column("tms_motoristas", coluna)
    op.drop_index("ix_tms_motoristas_contrato_id", table_name="tms_motoristas")
    op.drop_column("tms_motoristas", "contrato_id")

    for coluna in ("rastreador_valor_mensal", "rastreador_situacao", "rastreador_codigo", "rastreador_fornecedor",
                   "seguro_valor_mensal", "seguro_tipo", "valor_locacao_mensal", "locacao_fim", "locacao_inicio",
                   "proprietario", "coordenador", "valor_fipe", "tag"):
        op.drop_column("tms_veiculos", coluna)
    op.drop_index("ix_tms_veiculos_contrato_id", table_name="tms_veiculos")
    op.drop_column("tms_veiculos", "contrato_id")
