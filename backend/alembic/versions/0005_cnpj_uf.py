"""Padroniza CNPJ em 14 números e valida UF pela aplicação.

Revision ID: 0005_cnpj_uf
Revises: 0004_clients_projects
"""
from alembic import op
import sqlalchemy as sa

revision = "0005_cnpj_uf"
down_revision = "0004_clients_projects"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.execute("UPDATE clientes SET documento = REPLACE(REPLACE(REPLACE(REPLACE(documento, '.', ''), '/', ''), '-', ''), ' ', '') WHERE documento IS NOT NULL")
    op.execute("UPDATE clientes SET documento = NULL WHERE documento IS NOT NULL AND LENGTH(documento) <> 14")
    with op.batch_alter_table("clientes") as batch:
        batch.alter_column("documento", existing_type=sa.String(30), type_=sa.String(14), existing_nullable=True)


def downgrade() -> None:
    with op.batch_alter_table("clientes") as batch:
        batch.alter_column("documento", existing_type=sa.String(14), type_=sa.String(30), existing_nullable=True)
