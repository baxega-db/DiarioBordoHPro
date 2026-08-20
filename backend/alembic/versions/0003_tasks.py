"""Clientes, projetos e gestão completa de tarefas.

Revision ID: 0003_tasks
Revises: 0002_password_reset
"""
from alembic import op
import sqlalchemy as sa

revision = "0003_tasks"
down_revision = "0002_password_reset"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.create_table(
        "clientes",
        sa.Column("id", sa.BigInteger(), autoincrement=True, nullable=False),
        sa.Column("nome", sa.String(180), nullable=False),
        sa.Column("nome_fantasia", sa.String(180)),
        sa.Column("documento", sa.String(30)),
        sa.Column("ativo", sa.Boolean(), nullable=False, server_default=sa.true()),
        sa.Column("criado_em", sa.DateTime(timezone=True), nullable=False, server_default=sa.func.now()),
        sa.Column("atualizado_em", sa.DateTime(timezone=True), nullable=False, server_default=sa.func.now()),
        sa.PrimaryKeyConstraint("id"), sa.UniqueConstraint("documento"),
    )
    op.create_index("ix_clientes_nome", "clientes", ["nome"])
    op.create_table(
        "projetos",
        sa.Column("id", sa.BigInteger(), autoincrement=True, nullable=False),
        sa.Column("client_id", sa.BigInteger(), nullable=False),
        sa.Column("nome", sa.String(180), nullable=False),
        sa.Column("descricao", sa.Text()),
        sa.Column("situacao", sa.String(30), nullable=False, server_default="planejamento"),
        sa.Column("data_inicio", sa.Date()),
        sa.Column("data_previsao_termino", sa.Date()),
        sa.Column("ativo", sa.Boolean(), nullable=False, server_default=sa.true()),
        sa.Column("criado_em", sa.DateTime(timezone=True), nullable=False, server_default=sa.func.now()),
        sa.Column("atualizado_em", sa.DateTime(timezone=True), nullable=False, server_default=sa.func.now()),
        sa.ForeignKeyConstraint(["client_id"], ["clientes.id"], ondelete="RESTRICT"), sa.PrimaryKeyConstraint("id"),
    )
    op.create_index("ix_projetos_client_id", "projetos", ["client_id"])
    op.create_index("ix_projetos_situacao", "projetos", ["situacao"])
    op.create_table(
        "tarefas",
        sa.Column("id", sa.BigInteger(), autoincrement=True, nullable=False),
        sa.Column("project_id", sa.BigInteger(), nullable=False),
        sa.Column("responsible_id", sa.BigInteger()),
        sa.Column("created_by_id", sa.BigInteger(), nullable=False),
        sa.Column("titulo", sa.String(220), nullable=False),
        sa.Column("descricao", sa.Text()),
        sa.Column("situacao", sa.String(30), nullable=False, server_default="aberta"),
        sa.Column("prioridade", sa.String(20), nullable=False, server_default="media"),
        sa.Column("prazo", sa.Date()),
        sa.Column("percentual_concluido", sa.Integer(), nullable=False, server_default="0"),
        sa.Column("concluido_em", sa.DateTime(timezone=True)),
        sa.Column("criado_em", sa.DateTime(timezone=True), nullable=False, server_default=sa.func.now()),
        sa.Column("atualizado_em", sa.DateTime(timezone=True), nullable=False, server_default=sa.func.now()),
        sa.ForeignKeyConstraint(["project_id"], ["projetos.id"], ondelete="RESTRICT"),
        sa.ForeignKeyConstraint(["responsible_id"], ["usuarios.id"], ondelete="SET NULL"),
        sa.ForeignKeyConstraint(["created_by_id"], ["usuarios.id"], ondelete="RESTRICT"),
        sa.PrimaryKeyConstraint("id"),
    )
    for name, columns in [
        ("ix_tarefas_project_id", ["project_id"]), ("ix_tarefas_responsible_id", ["responsible_id"]),
        ("ix_tarefas_situacao", ["situacao"]), ("ix_tarefas_prioridade", ["prioridade"]),
        ("ix_tarefas_prazo", ["prazo"]), ("ix_tarefas_situacao_prazo", ["situacao", "prazo"]),
    ]:
        op.create_index(name, "tarefas", columns)
    op.create_table(
        "tarefas_participantes",
        sa.Column("task_id", sa.BigInteger(), nullable=False), sa.Column("user_id", sa.BigInteger(), nullable=False),
        sa.ForeignKeyConstraint(["task_id"], ["tarefas.id"], ondelete="CASCADE"),
        sa.ForeignKeyConstraint(["user_id"], ["usuarios.id"], ondelete="CASCADE"),
        sa.PrimaryKeyConstraint("task_id", "user_id"),
    )
    op.create_table(
        "tarefas_etapas",
        sa.Column("id", sa.BigInteger(), autoincrement=True, nullable=False), sa.Column("task_id", sa.BigInteger(), nullable=False),
        sa.Column("titulo", sa.String(220), nullable=False), sa.Column("ordem", sa.Integer(), nullable=False, server_default="0"),
        sa.Column("concluida", sa.Boolean(), nullable=False, server_default=sa.false()), sa.Column("concluida_em", sa.DateTime(timezone=True)),
        sa.Column("criado_em", sa.DateTime(timezone=True), nullable=False, server_default=sa.func.now()),
        sa.ForeignKeyConstraint(["task_id"], ["tarefas.id"], ondelete="CASCADE"), sa.PrimaryKeyConstraint("id"),
    )
    op.create_index("ix_tarefas_etapas_task_id", "tarefas_etapas", ["task_id"])
    op.create_table(
        "tarefas_comentarios",
        sa.Column("id", sa.BigInteger(), autoincrement=True, nullable=False), sa.Column("task_id", sa.BigInteger(), nullable=False),
        sa.Column("user_id", sa.BigInteger(), nullable=False), sa.Column("conteudo", sa.Text(), nullable=False),
        sa.Column("criado_em", sa.DateTime(timezone=True), nullable=False, server_default=sa.func.now()),
        sa.ForeignKeyConstraint(["task_id"], ["tarefas.id"], ondelete="CASCADE"),
        sa.ForeignKeyConstraint(["user_id"], ["usuarios.id"], ondelete="RESTRICT"), sa.PrimaryKeyConstraint("id"),
    )
    op.create_index("ix_tarefas_comentarios_task_id", "tarefas_comentarios", ["task_id"])
    op.create_table(
        "tarefas_anexos",
        sa.Column("id", sa.BigInteger(), autoincrement=True, nullable=False), sa.Column("task_id", sa.BigInteger(), nullable=False),
        sa.Column("uploaded_by_id", sa.BigInteger(), nullable=False), sa.Column("nome_original", sa.String(255), nullable=False),
        sa.Column("nome_armazenado", sa.String(255), nullable=False), sa.Column("tipo_conteudo", sa.String(120)),
        sa.Column("tamanho_bytes", sa.BigInteger(), nullable=False),
        sa.Column("criado_em", sa.DateTime(timezone=True), nullable=False, server_default=sa.func.now()),
        sa.ForeignKeyConstraint(["task_id"], ["tarefas.id"], ondelete="CASCADE"),
        sa.ForeignKeyConstraint(["uploaded_by_id"], ["usuarios.id"], ondelete="RESTRICT"),
        sa.PrimaryKeyConstraint("id"), sa.UniqueConstraint("nome_armazenado"),
    )
    op.create_index("ix_tarefas_anexos_task_id", "tarefas_anexos", ["task_id"])


def downgrade() -> None:
    op.drop_table("tarefas_anexos")
    op.drop_table("tarefas_comentarios")
    op.drop_table("tarefas_etapas")
    op.drop_table("tarefas_participantes")
    op.drop_table("tarefas")
    op.drop_table("projetos")
    op.drop_table("clientes")
