"""Diários de bordo, atividades, participantes e tarefas relacionadas.

Revision ID: 0006_diaries
Revises: 0005_cnpj_uf
"""
from alembic import op
import sqlalchemy as sa

revision = "0006_diaries"
down_revision = "0005_cnpj_uf"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.create_table(
        "diarios_bordo",
        sa.Column("id", sa.BigInteger(), autoincrement=True, nullable=False),
        sa.Column("project_id", sa.BigInteger(), nullable=False),
        sa.Column("created_by_id", sa.BigInteger(), nullable=False),
        sa.Column("data_atendimento", sa.Date(), nullable=False),
        sa.Column("tipo_atendimento", sa.String(30), nullable=False),
        sa.Column("hora_inicio", sa.Time()),
        sa.Column("hora_termino", sa.Time()),
        sa.Column("local_canal", sa.String(180)),
        sa.Column("resumo", sa.Text()),
        sa.Column("proximos_passos", sa.Text()),
        sa.Column("situacao", sa.String(20), nullable=False, server_default="rascunho"),
        sa.Column("finalizado_em", sa.DateTime(timezone=True)),
        sa.Column("criado_em", sa.DateTime(timezone=True), nullable=False, server_default=sa.func.now()),
        sa.Column("atualizado_em", sa.DateTime(timezone=True), nullable=False, server_default=sa.func.now()),
        sa.ForeignKeyConstraint(["project_id"], ["projetos.id"], ondelete="RESTRICT"),
        sa.ForeignKeyConstraint(["created_by_id"], ["usuarios.id"], ondelete="RESTRICT"),
        sa.PrimaryKeyConstraint("id"),
    )
    op.create_index("ix_diarios_bordo_project_id", "diarios_bordo", ["project_id"])
    op.create_index("ix_diarios_bordo_data_atendimento", "diarios_bordo", ["data_atendimento"])
    op.create_index("ix_diarios_bordo_tipo_atendimento", "diarios_bordo", ["tipo_atendimento"])
    op.create_index("ix_diarios_bordo_situacao", "diarios_bordo", ["situacao"])
    op.create_index("ix_diarios_data_situacao", "diarios_bordo", ["data_atendimento", "situacao"])

    op.create_table(
        "diarios_atividades",
        sa.Column("id", sa.BigInteger(), autoincrement=True, nullable=False),
        sa.Column("diary_id", sa.BigInteger(), nullable=False),
        sa.Column("titulo", sa.String(220), nullable=False),
        sa.Column("descricao", sa.Text()),
        sa.Column("ordem", sa.Integer(), nullable=False, server_default="0"),
        sa.Column("criado_em", sa.DateTime(timezone=True), nullable=False, server_default=sa.func.now()),
        sa.ForeignKeyConstraint(["diary_id"], ["diarios_bordo.id"], ondelete="CASCADE"),
        sa.PrimaryKeyConstraint("id"),
    )
    op.create_index("ix_diarios_atividades_diary_id", "diarios_atividades", ["diary_id"])

    op.create_table(
        "diarios_participantes",
        sa.Column("diary_id", sa.BigInteger(), nullable=False),
        sa.Column("user_id", sa.BigInteger(), nullable=False),
        sa.ForeignKeyConstraint(["diary_id"], ["diarios_bordo.id"], ondelete="CASCADE"),
        sa.ForeignKeyConstraint(["user_id"], ["usuarios.id"], ondelete="CASCADE"),
        sa.PrimaryKeyConstraint("diary_id", "user_id"),
    )
    op.create_table(
        "diarios_tarefas",
        sa.Column("diary_id", sa.BigInteger(), nullable=False),
        sa.Column("task_id", sa.BigInteger(), nullable=False),
        sa.ForeignKeyConstraint(["diary_id"], ["diarios_bordo.id"], ondelete="CASCADE"),
        sa.ForeignKeyConstraint(["task_id"], ["tarefas.id"], ondelete="RESTRICT"),
        sa.PrimaryKeyConstraint("diary_id", "task_id"),
    )


def downgrade() -> None:
    op.drop_table("diarios_tarefas")
    op.drop_table("diarios_participantes")
    op.drop_table("diarios_atividades")
    op.drop_table("diarios_bordo")
