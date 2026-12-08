"""Identidade da solicitação por empresa e vínculos reais de OC."""
from alembic import op
import sqlalchemy as sa

revision = '0027_suprimentos_apuracao'
down_revision = '0026_frota_conferencia'
branch_labels = None
depends_on = None


def upgrade():
    op.add_column('suprimentos_solicitacoes', sa.Column('empresa', sa.Integer(), nullable=False, server_default='1'))
    op.add_column('suprimentos_solicitacoes', sa.Column('ordens_compra_json', sa.Text()))
    op.add_column('suprimentos_solicitacoes', sa.Column('apurado_em', sa.DateTime(timezone=True)))
    # Sem exclusão/deduplicação automática: a constraint aborta se houver legado ambíguo.
    op.create_unique_constraint('uq_suprimentos_empresa_solicitacao', 'suprimentos_solicitacoes',
                               ['empresa', 'solicitacao', 'seq_solicitacao'])
    op.drop_constraint('uq_suprimentos_owner_solicitacao', 'suprimentos_solicitacoes', type_='unique')


def downgrade():
    raise RuntimeError('Preservar vínculos e auditoria da apuração; reversão requer backup validado.')
