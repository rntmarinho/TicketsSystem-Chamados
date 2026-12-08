"""TMS: modulo de transporte (substitui o TMS da Senior)

Revision ID: 0023_tms_modulo
Revises: 0022_pagamentos_itau
Create Date: 2026-09-22

Cadastros (clientes, contratos + itens, tipos de operacao, transportadoras,
motoristas, veiculos, rotas, tabelas de frete), Ordens de Servico com
eventos/ocorrencias, Ordens de Compra de frete de terceiro (padrao E420OCP),
log de integracao, parametros e perfis de acesso. Numeracao de OS e OC por
sequence propria (nextval), nao por MAX()+1 -- evita numero repetido com
duas pessoas criando OS ao mesmo tempo. Ver backend/tms/models.py.
"""
from alembic import op
import sqlalchemy as sa

revision = "0023_tms_modulo"
down_revision = "0022_pagamentos_itau"
branch_labels = None
depends_on = None


def _ts():
    return [
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False),
        sa.Column("updated_at", sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False),
    ]


def _enum(name, *values):
    return sa.Enum(*values, name=name, native_enum=False)


def upgrade() -> None:
    op.execute("CREATE SEQUENCE IF NOT EXISTS tms_os_numero_seq START 1")
    op.execute("CREATE SEQUENCE IF NOT EXISTS tms_oc_numero_seq START 1")

    op.create_table(
        "tms_clientes",
        sa.Column("id", sa.String(36), primary_key=True),
        sa.Column("codigo_senior", sa.String(20), nullable=True, unique=True),
        sa.Column("nome", sa.String(200), nullable=False, index=True),
        sa.Column("nome_fantasia", sa.String(120), nullable=True),
        sa.Column("documento", sa.String(14), nullable=True),
        sa.Column("cidade", sa.String(100), nullable=True),
        sa.Column("uf", sa.String(2), nullable=True),
        sa.Column("email", sa.String(200), nullable=True),
        sa.Column("telefone", sa.String(30), nullable=True),
        sa.Column("ativo", sa.Boolean(), nullable=False, server_default=sa.true()),
        sa.Column("origem", sa.String(10), nullable=False, server_default="MANUAL"),
        sa.Column("synced_at", sa.DateTime(timezone=True), nullable=True),
        *_ts(),
    )

    op.create_table(
        "tms_contratos",
        sa.Column("id", sa.String(36), primary_key=True),
        sa.Column("numero", sa.String(30), nullable=False, index=True),
        sa.Column("codigo_senior", sa.String(40), nullable=True, unique=True),
        sa.Column("codigo_empresa", sa.Integer(), nullable=True),
        sa.Column("codigo_filial", sa.Integer(), nullable=True),
        sa.Column("cliente_id", sa.String(36), sa.ForeignKey("tms_clientes.id", ondelete="SET NULL"), nullable=True, index=True),
        sa.Column("descricao", sa.String(255), nullable=False),
        sa.Column("tipo_contrato", sa.String(30), nullable=True),
        sa.Column("centro_custo", sa.String(20), nullable=True),
        sa.Column("data_inicio", sa.Date(), nullable=True),
        sa.Column("data_fim", sa.Date(), nullable=True),
        sa.Column("valor_contratado", sa.Numeric(14, 2), nullable=True),
        sa.Column("quantidade_contratada", sa.Numeric(14, 3), nullable=True),
        sa.Column("unidade_contratada", sa.String(10), nullable=True),
        sa.Column("situacao", _enum("tms_contrato_situacao", "ATIVO", "SUSPENSO", "ENCERRADO"),
                  nullable=False, server_default="ATIVO", index=True),
        sa.Column("situacao_senior", sa.String(5), nullable=True),
        sa.Column("responsavel_id", sa.Integer(), sa.ForeignKey("tbl_users.id", ondelete="SET NULL"), nullable=True),
        sa.Column("observacao", sa.Text(), nullable=True),
        sa.Column("origem", sa.String(10), nullable=False, server_default="MANUAL"),
        sa.Column("synced_at", sa.DateTime(timezone=True), nullable=True),
        *_ts(),
    )

    op.create_table(
        "tms_contrato_itens",
        sa.Column("id", sa.String(36), primary_key=True),
        sa.Column("contrato_id", sa.String(36), sa.ForeignKey("tms_contratos.id", ondelete="CASCADE"), nullable=False, index=True),
        sa.Column("sequencia", sa.Integer(), nullable=False, server_default="1"),
        sa.Column("codigo_servico", sa.String(20), nullable=True),
        sa.Column("descricao", sa.String(255), nullable=False),
        sa.Column("quantidade", sa.Numeric(14, 3), nullable=True),
        sa.Column("unidade", sa.String(10), nullable=True),
        sa.Column("preco_unitario", sa.Numeric(14, 4), nullable=True),
        sa.Column("centro_custo", sa.String(20), nullable=True),
        sa.Column("situacao_senior", sa.String(5), nullable=True),
        sa.Column("ativo", sa.Boolean(), nullable=False, server_default=sa.true()),
        *_ts(),
    )

    op.create_table(
        "tms_tipos_operacao",
        sa.Column("id", sa.String(36), primary_key=True),
        sa.Column("codigo", sa.String(20), nullable=False, unique=True),
        sa.Column("descricao", sa.String(120), nullable=False),
        sa.Column("categoria", _enum(
            "tms_tipo_operacao_categoria",
            "TRANSPORTE_CARGA", "TRANSPORTE_MINERIO", "COLETA", "ENTREGA", "TRANSFERENCIA",
            "LOCACAO_EQUIPAMENTO", "FRETE_DEDICADO", "MOBILIZACAO", "OUTRO",
        ), nullable=False, server_default="TRANSPORTE_CARGA"),
        sa.Column("unidade_padrao", sa.String(10), nullable=False, server_default="VIAGEM"),
        sa.Column("exige_veiculo", sa.Boolean(), nullable=False, server_default=sa.true()),
        sa.Column("exige_motorista", sa.Boolean(), nullable=False, server_default=sa.true()),
        sa.Column("gera_oc_terceiro", sa.Boolean(), nullable=False, server_default=sa.true()),
        sa.Column("envia_os_senior", sa.Boolean(), nullable=False, server_default=sa.false()),
        sa.Column("codigo_servico_venda", sa.String(20), nullable=True),
        sa.Column("codigo_servico_compra", sa.String(20), nullable=True),
        sa.Column("conta_financeira", sa.String(20), nullable=True),
        sa.Column("cor", sa.String(9), nullable=True),
        sa.Column("ativo", sa.Boolean(), nullable=False, server_default=sa.true()),
        sa.Column("origem", sa.String(10), nullable=False, server_default="MANUAL"),
        *_ts(),
    )

    op.create_table(
        "tms_transportadoras",
        sa.Column("id", sa.String(36), primary_key=True),
        sa.Column("codigo_senior", sa.String(20), nullable=True, unique=True),
        sa.Column("nome", sa.String(200), nullable=False, index=True),
        sa.Column("documento", sa.String(14), nullable=True),
        sa.Column("rntrc", sa.String(20), nullable=True),
        sa.Column("cidade", sa.String(100), nullable=True),
        sa.Column("uf", sa.String(2), nullable=True),
        sa.Column("telefone", sa.String(30), nullable=True),
        sa.Column("email", sa.String(200), nullable=True),
        sa.Column("ativo", sa.Boolean(), nullable=False, server_default=sa.true()),
        sa.Column("origem", sa.String(10), nullable=False, server_default="MANUAL"),
        sa.Column("synced_at", sa.DateTime(timezone=True), nullable=True),
        *_ts(),
    )

    op.create_table(
        "tms_motoristas",
        sa.Column("id", sa.String(36), primary_key=True),
        sa.Column("nome", sa.String(200), nullable=False, index=True),
        sa.Column("cpf", sa.String(11), nullable=True, unique=True),
        sa.Column("matricula", sa.String(20), nullable=True),
        sa.Column("vinculo", _enum("tms_motorista_vinculo", "FUNCIONARIO", "AGREGADO", "TERCEIRO"),
                  nullable=False, server_default="FUNCIONARIO"),
        sa.Column("transportadora_id", sa.String(36), sa.ForeignKey("tms_transportadoras.id", ondelete="SET NULL"), nullable=True),
        sa.Column("cnh_numero", sa.String(20), nullable=True),
        sa.Column("cnh_categoria", sa.String(3), nullable=True),
        sa.Column("cnh_validade", sa.Date(), nullable=True),
        sa.Column("mopp_validade", sa.Date(), nullable=True),
        sa.Column("aso_validade", sa.Date(), nullable=True),
        sa.Column("telefone", sa.String(30), nullable=True),
        sa.Column("ativo", sa.Boolean(), nullable=False, server_default=sa.true()),
        sa.Column("observacao", sa.Text(), nullable=True),
        sa.Column("origem", sa.String(10), nullable=False, server_default="MANUAL"),
        *_ts(),
    )

    op.create_table(
        "tms_veiculos",
        sa.Column("id", sa.String(36), primary_key=True),
        sa.Column("placa", sa.String(8), nullable=False, unique=True),
        sa.Column("frota", sa.String(20), nullable=True),
        sa.Column("tipo", _enum(
            "tms_veiculo_tipo",
            "CAVALO_MECANICO", "CARRETA", "BITREM", "RODOTREM", "TRUCK", "TOCO", "BASCULANTE",
            "PRANCHA", "MUNCK", "CAMINHAO_PIPA", "VAN", "UTILITARIO", "CAMINHONETE", "OUTRO",
        ), nullable=False, server_default="TRUCK"),
        sa.Column("propriedade", _enum("tms_veiculo_propriedade", "PROPRIO", "AGREGADO", "TERCEIRO"),
                  nullable=False, server_default="PROPRIO"),
        sa.Column("transportadora_id", sa.String(36), sa.ForeignKey("tms_transportadoras.id", ondelete="SET NULL"), nullable=True),
        sa.Column("motorista_padrao_id", sa.String(36), sa.ForeignKey("tms_motoristas.id", ondelete="SET NULL"), nullable=True),
        sa.Column("marca", sa.String(60), nullable=True),
        sa.Column("modelo", sa.String(80), nullable=True),
        sa.Column("ano", sa.Integer(), nullable=True),
        sa.Column("renavam", sa.String(20), nullable=True),
        sa.Column("chassi", sa.String(30), nullable=True),
        sa.Column("capacidade_kg", sa.Numeric(12, 2), nullable=True),
        sa.Column("capacidade_m3", sa.Numeric(10, 2), nullable=True),
        sa.Column("centro_custo", sa.String(20), nullable=True),
        sa.Column("vencimento_licenciamento", sa.Date(), nullable=True),
        sa.Column("vencimento_tacografo", sa.Date(), nullable=True),
        sa.Column("vencimento_seguro", sa.Date(), nullable=True),
        sa.Column("ativo", sa.Boolean(), nullable=False, server_default=sa.true()),
        sa.Column("observacao", sa.Text(), nullable=True),
        sa.Column("origem", sa.String(10), nullable=False, server_default="MANUAL"),
        *_ts(),
    )

    op.create_table(
        "tms_rotas",
        sa.Column("id", sa.String(36), primary_key=True),
        sa.Column("codigo", sa.String(20), nullable=True, unique=True),
        sa.Column("descricao", sa.String(150), nullable=False),
        sa.Column("origem_cidade", sa.String(100), nullable=True),
        sa.Column("origem_uf", sa.String(2), nullable=True),
        sa.Column("destino_cidade", sa.String(100), nullable=True),
        sa.Column("destino_uf", sa.String(2), nullable=True),
        sa.Column("distancia_km", sa.Numeric(10, 1), nullable=True),
        sa.Column("tempo_previsto_horas", sa.Numeric(6, 1), nullable=True),
        sa.Column("pedagio_previsto", sa.Numeric(12, 2), nullable=True),
        sa.Column("ativo", sa.Boolean(), nullable=False, server_default=sa.true()),
        sa.Column("observacao", sa.Text(), nullable=True),
        sa.Column("origem", sa.String(10), nullable=False, server_default="MANUAL"),
        *_ts(),
    )

    op.create_table(
        "tms_tabelas_frete",
        sa.Column("id", sa.String(36), primary_key=True),
        sa.Column("descricao", sa.String(150), nullable=False),
        sa.Column("contrato_id", sa.String(36), sa.ForeignKey("tms_contratos.id", ondelete="CASCADE"), nullable=True, index=True),
        sa.Column("tipo_operacao_id", sa.String(36), sa.ForeignKey("tms_tipos_operacao.id", ondelete="CASCADE"), nullable=True),
        sa.Column("rota_id", sa.String(36), sa.ForeignKey("tms_rotas.id", ondelete="CASCADE"), nullable=True),
        sa.Column("tipo_veiculo", sa.String(30), nullable=True),
        sa.Column("unidade", sa.String(10), nullable=False, server_default="VIAGEM"),
        sa.Column("valor_venda", sa.Numeric(14, 4), nullable=True),
        sa.Column("valor_compra", sa.Numeric(14, 4), nullable=True),
        sa.Column("vigencia_inicio", sa.Date(), nullable=True),
        sa.Column("vigencia_fim", sa.Date(), nullable=True),
        sa.Column("ativo", sa.Boolean(), nullable=False, server_default=sa.true()),
        sa.Column("origem", sa.String(10), nullable=False, server_default="MANUAL"),
        *_ts(),
    )

    op.create_table(
        "tms_ordens_servico",
        sa.Column("id", sa.String(36), primary_key=True),
        sa.Column("numero", sa.Integer(), nullable=False, unique=True,
                  server_default=sa.text("nextval('tms_os_numero_seq')")),
        sa.Column("status", _enum("tms_os_status", "ABERTA", "PROGRAMADA", "EM_ANDAMENTO", "CONCLUIDA", "FATURADA", "CANCELADA"),
                  nullable=False, server_default="ABERTA", index=True),
        sa.Column("contrato_id", sa.String(36), sa.ForeignKey("tms_contratos.id", ondelete="SET NULL"), nullable=True, index=True),
        sa.Column("contrato_item_id", sa.String(36), sa.ForeignKey("tms_contrato_itens.id", ondelete="SET NULL"), nullable=True),
        sa.Column("cliente_id", sa.String(36), sa.ForeignKey("tms_clientes.id", ondelete="SET NULL"), nullable=True, index=True),
        sa.Column("tipo_operacao_id", sa.String(36), sa.ForeignKey("tms_tipos_operacao.id", ondelete="SET NULL"), nullable=True, index=True),
        sa.Column("rota_id", sa.String(36), sa.ForeignKey("tms_rotas.id", ondelete="SET NULL"), nullable=True, index=True),
        sa.Column("origem", sa.String(150), nullable=True),
        sa.Column("destino", sa.String(150), nullable=True),
        sa.Column("veiculo_id", sa.String(36), sa.ForeignKey("tms_veiculos.id", ondelete="SET NULL"), nullable=True, index=True),
        sa.Column("veiculo_reboque_id", sa.String(36), sa.ForeignKey("tms_veiculos.id", ondelete="SET NULL"), nullable=True),
        sa.Column("motorista_id", sa.String(36), sa.ForeignKey("tms_motoristas.id", ondelete="SET NULL"), nullable=True, index=True),
        sa.Column("transportadora_id", sa.String(36), sa.ForeignKey("tms_transportadoras.id", ondelete="SET NULL"), nullable=True, index=True),
        sa.Column("data_programada", sa.DateTime(timezone=True), nullable=True, index=True),
        sa.Column("data_prevista_chegada", sa.DateTime(timezone=True), nullable=True),
        sa.Column("data_inicio", sa.DateTime(timezone=True), nullable=True),
        sa.Column("data_fim", sa.DateTime(timezone=True), nullable=True, index=True),
        sa.Column("produto", sa.String(120), nullable=True),
        sa.Column("quantidade", sa.Numeric(14, 3), nullable=True),
        sa.Column("unidade", sa.String(10), nullable=True),
        sa.Column("peso_kg", sa.Numeric(14, 2), nullable=True),
        sa.Column("volume_m3", sa.Numeric(12, 3), nullable=True),
        sa.Column("km_inicial", sa.Numeric(12, 1), nullable=True),
        sa.Column("km_final", sa.Numeric(12, 1), nullable=True),
        sa.Column("valor_unitario", sa.Numeric(14, 4), nullable=True),
        sa.Column("valor_frete", sa.Numeric(14, 2), nullable=True),
        sa.Column("valor_pedagio", sa.Numeric(12, 2), nullable=True),
        sa.Column("custo_terceiro", sa.Numeric(14, 2), nullable=True),
        sa.Column("outros_custos", sa.Numeric(12, 2), nullable=True),
        sa.Column("centro_custo", sa.String(20), nullable=True, index=True),
        sa.Column("nota_fiscal", sa.String(120), nullable=True),
        sa.Column("cte_numero", sa.String(60), nullable=True),
        sa.Column("mdfe_numero", sa.String(60), nullable=True),
        sa.Column("ticket_balanca", sa.String(60), nullable=True),
        sa.Column("pedido_cliente", sa.String(60), nullable=True),
        sa.Column("solicitante", sa.String(120), nullable=True),
        sa.Column("observacao", sa.Text(), nullable=True),
        sa.Column("motivo_cancelamento", sa.Text(), nullable=True),
        sa.Column("origem_registro", sa.String(10), nullable=False, server_default="MANUAL"),
        sa.Column("numero_legado", sa.String(30), nullable=True, index=True),
        sa.Column("senior_status", _enum("tms_senior_envio_status", "NAO_APLICAVEL", "PENDENTE", "ENVIADO", "ERRO"),
                  nullable=False, server_default="NAO_APLICAVEL", index=True),
        sa.Column("senior_numero", sa.String(30), nullable=True),
        sa.Column("senior_enviado_em", sa.DateTime(timezone=True), nullable=True),
        sa.Column("senior_mensagem", sa.Text(), nullable=True),
        sa.Column("senior_tentativas", sa.Integer(), nullable=False, server_default="0"),
        sa.Column("created_by", sa.Integer(), sa.ForeignKey("tbl_users.id", ondelete="SET NULL"), nullable=True),
        sa.Column("updated_by", sa.Integer(), sa.ForeignKey("tbl_users.id", ondelete="SET NULL"), nullable=True),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False, index=True),
        sa.Column("updated_at", sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False),
    )

    op.create_table(
        "tms_os_eventos",
        sa.Column("id", sa.String(36), primary_key=True),
        sa.Column("os_id", sa.String(36), sa.ForeignKey("tms_ordens_servico.id", ondelete="CASCADE"), nullable=False, index=True),
        sa.Column("tipo", sa.String(20), nullable=False),
        sa.Column("descricao", sa.String(500), nullable=False),
        sa.Column("dados_json", sa.Text(), nullable=True),
        sa.Column("user_id", sa.Integer(), sa.ForeignKey("tbl_users.id", ondelete="SET NULL"), nullable=True),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False),
    )

    op.create_table(
        "tms_ocorrencias",
        sa.Column("id", sa.String(36), primary_key=True),
        sa.Column("os_id", sa.String(36), sa.ForeignKey("tms_ordens_servico.id", ondelete="CASCADE"), nullable=False, index=True),
        sa.Column("tipo", _enum(
            "tms_ocorrencia_tipo",
            "ATRASO", "AVARIA", "SINISTRO", "QUEBRA_VEICULO", "MANUTENCAO", "DIVERGENCIA_PESO",
            "DOCUMENTACAO", "FILA_ESPERA", "CLIMA", "OUTRO",
        ), nullable=False),
        sa.Column("descricao", sa.Text(), nullable=False),
        sa.Column("data_ocorrencia", sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False),
        sa.Column("impacto_horas", sa.Numeric(6, 1), nullable=True),
        sa.Column("custo", sa.Numeric(12, 2), nullable=True),
        sa.Column("resolvida", sa.Boolean(), nullable=False, server_default=sa.false()),
        sa.Column("resolvida_em", sa.DateTime(timezone=True), nullable=True),
        sa.Column("user_id", sa.Integer(), sa.ForeignKey("tbl_users.id", ondelete="SET NULL"), nullable=True),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False),
    )

    op.create_table(
        "tms_ordens_compra",
        sa.Column("id", sa.String(36), primary_key=True),
        sa.Column("numero", sa.Integer(), nullable=False, unique=True,
                  server_default=sa.text("nextval('tms_oc_numero_seq')")),
        sa.Column("status", _enum("tms_oc_status", "RASCUNHO", "ENVIADA", "ERRO_ENVIO", "CANCELADA"),
                  nullable=False, server_default="RASCUNHO", index=True),
        sa.Column("transportadora_id", sa.String(36), sa.ForeignKey("tms_transportadoras.id", ondelete="SET NULL"), nullable=True, index=True),
        sa.Column("contrato_id", sa.String(36), sa.ForeignKey("tms_contratos.id", ondelete="SET NULL"), nullable=True, index=True),
        sa.Column("centro_custo", sa.String(20), nullable=True),
        sa.Column("codigo_fornecedor_senior", sa.String(20), nullable=True),
        sa.Column("condicao_pagamento", sa.String(10), nullable=True),
        sa.Column("data_emissao", sa.Date(), nullable=True),
        sa.Column("data_entrega", sa.Date(), nullable=True),
        sa.Column("observacao", sa.Text(), nullable=True),
        sa.Column("valor_total", sa.Numeric(14, 2), nullable=False, server_default="0"),
        sa.Column("gerada_automaticamente", sa.Boolean(), nullable=False, server_default=sa.false()),
        sa.Column("senior_numero_oc", sa.String(30), nullable=True, index=True),
        sa.Column("senior_registro_manual", sa.Boolean(), nullable=False, server_default=sa.false()),
        sa.Column("senior_sitapr", sa.String(3), nullable=True),
        sa.Column("senior_sitapr_descricao", sa.String(30), nullable=True),
        sa.Column("senior_status_synced_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column("senior_enviado_em", sa.DateTime(timezone=True), nullable=True),
        sa.Column("senior_mensagem", sa.Text(), nullable=True),
        sa.Column("senior_tentativas", sa.Integer(), nullable=False, server_default="0"),
        sa.Column("payload_ultimo_envio", sa.Text(), nullable=True),
        sa.Column("motivo_cancelamento", sa.Text(), nullable=True),
        sa.Column("created_by", sa.Integer(), sa.ForeignKey("tbl_users.id", ondelete="SET NULL"), nullable=True),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False, index=True),
        sa.Column("updated_at", sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False),
    )

    op.create_table(
        "tms_oc_itens",
        sa.Column("id", sa.String(36), primary_key=True),
        sa.Column("oc_id", sa.String(36), sa.ForeignKey("tms_ordens_compra.id", ondelete="CASCADE"), nullable=False, index=True),
        sa.Column("os_id", sa.String(36), sa.ForeignKey("tms_ordens_servico.id", ondelete="SET NULL"), nullable=True, index=True),
        sa.Column("descricao", sa.String(300), nullable=False),
        sa.Column("codigo_servico", sa.String(20), nullable=True),
        sa.Column("quantidade", sa.Numeric(14, 4), nullable=False, server_default="1"),
        sa.Column("unidade", sa.String(10), nullable=True),
        sa.Column("valor_unitario", sa.Numeric(14, 4), nullable=False, server_default="0"),
        sa.Column("centro_custo", sa.String(20), nullable=True),
        sa.Column("conta_financeira", sa.String(20), nullable=True),
        sa.Column("ordem", sa.Integer(), nullable=False, server_default="0"),
    )

    op.create_table(
        "tms_integracao_logs",
        sa.Column("id", sa.String(36), primary_key=True),
        sa.Column("tipo", sa.String(30), nullable=False, index=True),
        sa.Column("entidade", sa.String(40), nullable=True),
        sa.Column("sucesso", sa.Boolean(), nullable=False, server_default=sa.true()),
        sa.Column("mensagem", sa.String(500), nullable=True),
        sa.Column("total", sa.Integer(), nullable=False, server_default="0"),
        sa.Column("criados", sa.Integer(), nullable=False, server_default="0"),
        sa.Column("atualizados", sa.Integer(), nullable=False, server_default="0"),
        sa.Column("erros", sa.Integer(), nullable=False, server_default="0"),
        sa.Column("detalhes_json", sa.Text(), nullable=True),
        sa.Column("user_id", sa.Integer(), sa.ForeignKey("tbl_users.id", ondelete="SET NULL"), nullable=True),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False, index=True),
    )

    op.create_table(
        "tms_config",
        sa.Column("chave", sa.String(60), primary_key=True),
        sa.Column("valor", sa.Text(), nullable=True),
        sa.Column("updated_by", sa.Integer(), sa.ForeignKey("tbl_users.id", ondelete="SET NULL"), nullable=True),
        sa.Column("updated_at", sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False),
    )

    op.create_table(
        "tms_permissoes",
        sa.Column("user_id", sa.Integer(), sa.ForeignKey("tbl_users.id", ondelete="CASCADE"), primary_key=True),
        sa.Column("perfil", _enum("tms_perfil", "SEM_ACESSO", "CONSULTA", "OPERADOR", "GESTOR"), nullable=False),
        sa.Column("updated_by", sa.Integer(), sa.ForeignKey("tbl_users.id", ondelete="SET NULL"), nullable=True),
        sa.Column("updated_at", sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False),
    )


def downgrade() -> None:
    for tabela in (
        "tms_permissoes", "tms_config", "tms_integracao_logs", "tms_oc_itens", "tms_ordens_compra",
        "tms_ocorrencias", "tms_os_eventos", "tms_ordens_servico", "tms_tabelas_frete", "tms_rotas",
        "tms_veiculos", "tms_motoristas", "tms_transportadoras", "tms_tipos_operacao",
        "tms_contrato_itens", "tms_contratos", "tms_clientes",
    ):
        op.drop_table(tabela)
    op.execute("DROP SEQUENCE IF EXISTS tms_oc_numero_seq")
    op.execute("DROP SEQUENCE IF EXISTS tms_os_numero_seq")
