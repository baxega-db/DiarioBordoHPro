"""Vínculos de usuários implantadores com clientes e projetos.

Revision ID: 0007_user_assignments
Revises: 0006_diaries
"""
from alembic import op
import sqlalchemy as sa

revision = "0007_user_assignments"
down_revision = "0006_diaries"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.create_table(
        "usuarios_clientes",
        sa.Column("user_id", sa.BigInteger(), nullable=False),
        sa.Column("client_id", sa.BigInteger(), nullable=False),
        sa.ForeignKeyConstraint(["user_id"], ["usuarios.id"], ondelete="CASCADE"),
        sa.ForeignKeyConstraint(["client_id"], ["clientes.id"], ondelete="CASCADE"),
        sa.PrimaryKeyConstraint("user_id", "client_id"),
    )
    op.create_table(
        "usuarios_projetos",
        sa.Column("user_id", sa.BigInteger(), nullable=False),
        sa.Column("project_id", sa.BigInteger(), nullable=False),
        sa.ForeignKeyConstraint(["user_id"], ["usuarios.id"], ondelete="CASCADE"),
        sa.ForeignKeyConstraint(["project_id"], ["projetos.id"], ondelete="CASCADE"),
        sa.PrimaryKeyConstraint("user_id", "project_id"),
    )


def downgrade() -> None:
    op.drop_table("usuarios_projetos")
    op.drop_table("usuarios_clientes")
