"""Registros da frota e referências da migração do GFV."""
from alembic import op
import sqlalchemy as sa

revision = "0030_frota_registros_senior"
down_revision = "0028_barras_boleto_48"
branch_labels = None
depends_on = None


def upgrade():
    op.create_table(
        "tms_frota_registros",
        sa.Column("id", sa.String(36), primary_key=True),
        sa.Column("veiculo_id", sa.String(36), sa.ForeignKey("tms_veiculos.id", ondelete="SET NULL")),
        sa.Column("anexo_id", sa.String(36), sa.ForeignKey("attachments.id", ondelete="RESTRICT")),
        sa.Column("registro_origem_id", sa.String(36), sa.ForeignKey("tms_frota_registros.id", ondelete="RESTRICT")),
        sa.Column("chave_senior", sa.String(64), unique=True),
        sa.Column("categoria", sa.String(30), nullable=False),
        sa.Column("secao", sa.String(120), nullable=False),
        sa.Column("titulo", sa.String(220), nullable=False),
        sa.Column("data", sa.Date()),
        sa.Column("situacao", sa.String(100)),
        sa.Column("referencia", sa.String(120)),
        sa.Column("placa_origem", sa.String(12)),
        sa.Column("fonte", sa.String(240)),
        sa.Column("dados", sa.JSON(), nullable=False),
        sa.Column("evidencias", sa.JSON()),
        sa.Column("updated_by", sa.Integer(), sa.ForeignKey("tbl_users.id", ondelete="SET NULL")),
        sa.Column("versao", sa.Integer(), nullable=False, server_default="1"),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False, server_default=sa.func.now()),
        sa.Column("updated_at", sa.DateTime(timezone=True), nullable=False, server_default=sa.func.now()),
    )
    op.create_index("ix_frota_registros_categoria_data", "tms_frota_registros", ["categoria", "data"])
    op.create_index("ix_frota_registros_veiculo_data", "tms_frota_registros", ["veiculo_id", "data"])
    op.create_index("ix_frota_registros_anexo", "tms_frota_registros", ["anexo_id"])


def downgrade():
    raise RuntimeError("Restaure a cópia validada para reverter esta migração com os dados.")
