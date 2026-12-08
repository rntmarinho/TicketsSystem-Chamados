"""codigo_barras_boleto: 44 -> 48 (linha digitavel de boleto tem 47, convenio 48)."""
from alembic import op
import sqlalchemy as sa

revision = "0028_barras_boleto_48"
down_revision = "0027_suprimentos_apuracao"
branch_labels = None
depends_on = None


def upgrade():
    op.alter_column("finance_titulos_pagar", "codigo_barras_boleto", existing_type=sa.String(44), type_=sa.String(48), existing_nullable=True)


def downgrade():
    # Volta a 44 so se nenhum valor passar disso (senao o Postgres recusa e a migration aborta sem perder dado).
    op.alter_column("finance_titulos_pagar", "codigo_barras_boleto", existing_type=sa.String(48), type_=sa.String(44), existing_nullable=True)
