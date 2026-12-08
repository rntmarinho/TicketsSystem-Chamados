"""Gestão de frota e conferência prévia do Financeiro, sem emissão no TMS."""
from alembic import op
import sqlalchemy as sa

revision = '0026_frota_conferencia'
down_revision = '0025_tms_agenda_medicao'
branch_labels = None
depends_on = None


def fk(nome, tabela, nullable=True):
    return sa.Column(nome, sa.String(36), sa.ForeignKey(tabela + '.id', ondelete='RESTRICT'), nullable=nullable)


def base():
    return [sa.Column('id', sa.String(36), primary_key=True),
        sa.Column('ativo', sa.Boolean(), server_default=sa.true(), nullable=False),
        sa.Column('observacao', sa.Text()),
        sa.Column('created_at', sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False),
        sa.Column('updated_at', sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False)]


def upgrade():
    op.add_column('tms_contratos', sa.Column('criterio_medicao', sa.String(25), nullable=False, server_default='USO_CONFIRMADO'))
    for nome, tipo, padrao in [('codigo_gfv', sa.String(30), None), ('numero_patrimonio', sa.String(40), None),
        ('ano_fabricacao', sa.Integer(), None), ('incluir_custos', sa.Boolean(), sa.true()),
        ('rateio_custo_fixo', sa.String(15), 'CALENDARIO')]:
        op.add_column('tms_veiculos', sa.Column(nome, tipo, server_default=padrao, nullable=padrao is None))
    op.create_unique_constraint('uq_tms_veiculo_codigo_gfv', 'tms_veiculos', ['codigo_gfv'])
    op.create_table('tms_conferencias', sa.Column('id', sa.String(36), primary_key=True),
        sa.Column('titulo', sa.String(200), nullable=False), sa.Column('categoria', sa.String(30), nullable=False),
        sa.Column('competencia', sa.String(7), nullable=False, index=True),
        sa.Column('status', sa.String(25), nullable=False, server_default='RASCUNHO', index=True),
        sa.Column('versao', sa.Integer(), nullable=False, server_default='1'),
        sa.Column('dados_json', sa.Text(), nullable=False), fk('veiculo_id', 'tms_veiculos'),
        fk('contrato_id', 'tms_contratos'),
        sa.Column('created_by', sa.Integer(), sa.ForeignKey('tbl_users.id'), nullable=False),
        fk('finance_demand_id', 'finance_demands'),
        sa.Column('created_at', sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False),
        sa.Column('updated_at', sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False),
        sa.UniqueConstraint('finance_demand_id', name='uq_tms_conferencia_demanda'))
    op.create_table('tms_conferencia_eventos', sa.Column('id', sa.String(36), primary_key=True),
        fk('conferencia_id', 'tms_conferencias', False), sa.Column('acao', sa.String(40), nullable=False),
        sa.Column('motivo', sa.Text()), sa.Column('snapshot_json', sa.Text(), nullable=False),
        sa.Column('user_id', sa.Integer(), sa.ForeignKey('tbl_users.id'), nullable=False),
        sa.Column('created_at', sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False))
    op.create_index('ix_tms_conferencia_eventos_conferencia_id', 'tms_conferencia_eventos', ['conferencia_id'])
    op.add_column('attachments', fk('conferencia_id', 'tms_conferencias'))
    op.create_index('ix_attachments_conferencia_id', 'attachments', ['conferencia_id'])
    op.create_table('tms_lotacoes', *base(), fk('veiculo_id', 'tms_veiculos', False),
        fk('contrato_id', 'tms_contratos', False), sa.Column('data_inicio', sa.Date(), nullable=False), sa.Column('data_fim', sa.Date()))
    op.create_index('ix_tms_lotacoes_veiculo_id', 'tms_lotacoes', ['veiculo_id'])
    op.create_index('ix_tms_lotacoes_contrato_id', 'tms_lotacoes', ['contrato_id'])
    op.create_table('tms_acessorios', *base(), sa.Column('identificador', sa.String(60), nullable=False, unique=True),
        sa.Column('descricao', sa.String(150), nullable=False), sa.Column('tipo', sa.String(30), nullable=False, server_default='RASTREADOR'),
        sa.Column('qrcode', sa.String(60)), fk('veiculo_id', 'tms_veiculos'), sa.Column('instalacao', sa.Date()),
        sa.Column('retirada', sa.Date()), sa.Column('valor', sa.Numeric(12, 2)),
        sa.Column('situacao', sa.String(30), nullable=False, server_default='ESTOQUE'))
    op.create_table('tms_multas', *base(), sa.Column('numero', sa.String(60), nullable=False, unique=True),
        fk('veiculo_id', 'tms_veiculos', False), fk('motorista_id', 'tms_motoristas'), sa.Column('data', sa.Date(), nullable=False),
        sa.Column('vencimento', sa.Date()), sa.Column('prazo_indicacao', sa.Date()),
        sa.Column('orgao', sa.String(150), nullable=False), sa.Column('infracao', sa.String(255), nullable=False),
        sa.Column('pontos', sa.Integer()), sa.Column('valor', sa.Numeric(12, 2), nullable=False),
        sa.Column('situacao', sa.String(30), nullable=False, server_default='PENDENTE'))
    op.create_table('tms_cartoes', *base(), sa.Column('numero', sa.String(60), nullable=False, unique=True),
        fk('motorista_id', 'tms_motoristas', False), fk('contrato_id', 'tms_contratos'),
        sa.Column('entrega', sa.Date(), nullable=False), sa.Column('devolucao', sa.Date()),
        sa.Column('situacao', sa.String(30), nullable=False, server_default='ENTREGUE'))
    op.create_table('tms_vistorias', *base(), fk('veiculo_id', 'tms_veiculos', False), fk('motorista_id', 'tms_motoristas'),
        sa.Column('data', sa.Date(), nullable=False), sa.Column('resultado', sa.String(30), nullable=False),
        sa.Column('itens', sa.Text(), nullable=False), sa.Column('pendencias', sa.Text()))
    op.create_table('tms_medicao_versoes', sa.Column('id', sa.String(36), primary_key=True), fk('medicao_id', 'tms_medicoes', False),
        sa.Column('matriz_json', sa.Text(), nullable=False), sa.Column('valor_apurado', sa.Numeric(14, 2)),
        sa.Column('observacao', sa.Text()), sa.Column('user_id', sa.Integer(), sa.ForeignKey('tbl_users.id'), nullable=False),
        sa.Column('created_at', sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False))
    op.create_index('ix_tms_medicao_versoes_medicao_id', 'tms_medicao_versoes', ['medicao_id'])
    # Dados legados preservados. Desativa automações antigas mesmo em instalações com parâmetros salvos.
    op.execute(sa.text("UPDATE tms_config SET valor='false' WHERE chave IN ('oc_geracao_automatica', 'oc_envio_automatico', 'senior_envio_oc_habilitado', 'senior_envio_os_habilitado', 'mostrar_campos_carga', 'mostrar_documentos_transporte')"))


def downgrade():
    # Não apagar conferências, anexos ou históricos através de rollback de código.
    raise RuntimeError('Migração com dados de auditoria. Restaure backup validado para reverter o schema.')
