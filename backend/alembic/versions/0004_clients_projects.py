"""Cadastro completo de clientes, contatos e projetos.

Revision ID: 0004_clients_projects
Revises: 0003_tasks
"""
from alembic import op
import sqlalchemy as sa

revision = "0004_clients_projects"
down_revision = "0003_tasks"
branch_labels = None
depends_on = None


def upgrade() -> None:
    for name, column_type in [
        ("email", sa.String(255)), ("telefone", sa.String(30)), ("website", sa.String(255)),
        ("cep", sa.String(12)), ("endereco", sa.String(255)), ("numero", sa.String(20)),
        ("complemento", sa.String(100)), ("bairro", sa.String(100)), ("cidade", sa.String(120)),
        ("uf", sa.String(2)), ("observacoes", sa.Text()),
    ]:
        op.add_column("clientes", sa.Column(name, column_type))

    op.create_table(
        "clientes_contatos",
        sa.Column("id", sa.BigInteger(), autoincrement=True, nullable=False),
        sa.Column("client_id", sa.BigInteger(), nullable=False),
        sa.Column("nome", sa.String(150), nullable=False),
        sa.Column("cargo", sa.String(100)),
        sa.Column("email", sa.String(255)),
        sa.Column("telefone", sa.String(30)),
        sa.Column("principal", sa.Boolean(), nullable=False, server_default=sa.false()),
        sa.Column("ativo", sa.Boolean(), nullable=False, server_default=sa.true()),
        sa.Column("criado_em", sa.DateTime(timezone=True), nullable=False, server_default=sa.func.now()),
        sa.ForeignKeyConstraint(["client_id"], ["clientes.id"], ondelete="CASCADE"),
        sa.PrimaryKeyConstraint("id"),
    )
    op.create_index("ix_clientes_contatos_client_id", "clientes_contatos", ["client_id"])

    with op.batch_alter_table("projetos") as batch:
        batch.add_column(sa.Column("coordinator_id", sa.BigInteger()))
        batch.add_column(sa.Column("codigo_interno", sa.String(50)))
        batch.add_column(sa.Column("data_termino", sa.Date()))
        batch.add_column(sa.Column("observacoes", sa.Text()))
        batch.create_foreign_key("fk_projetos_coordenador", "usuarios", ["coordinator_id"], ["id"], ondelete="SET NULL")
        batch.create_index("ix_projetos_coordinator_id", ["coordinator_id"])
        batch.create_unique_constraint("uq_projetos_codigo_interno", ["codigo_interno"])


def downgrade() -> None:
    with op.batch_alter_table("projetos") as batch:
        batch.drop_constraint("uq_projetos_codigo_interno", type_="unique")
        batch.drop_index("ix_projetos_coordinator_id")
        batch.drop_constraint("fk_projetos_coordenador", type_="foreignkey")
        for column in ["observacoes", "data_termino", "codigo_interno", "coordinator_id"]:
            batch.drop_column(column)
    op.drop_table("clientes_contatos")
    for column in ["observacoes", "uf", "cidade", "bairro", "complemento", "numero", "endereco", "cep", "website", "telefone", "email"]:
        op.drop_column("clientes", column)
