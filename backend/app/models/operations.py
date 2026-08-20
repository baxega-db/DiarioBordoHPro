from datetime import date, datetime, time

from sqlalchemy import Boolean, Date, DateTime, ForeignKey, Index, Integer, String, Text, Time, func
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.db.base import Base
from app.models.identity import ID_TYPE, User


class TaskParticipant(Base):
    __tablename__ = "tarefas_participantes"
    task_id: Mapped[int] = mapped_column(ID_TYPE, ForeignKey("tarefas.id", ondelete="CASCADE"), primary_key=True)
    user_id: Mapped[int] = mapped_column(ID_TYPE, ForeignKey("usuarios.id", ondelete="CASCADE"), primary_key=True)


class DiaryParticipant(Base):
    __tablename__ = "diarios_participantes"
    diary_id: Mapped[int] = mapped_column(ID_TYPE, ForeignKey("diarios_bordo.id", ondelete="CASCADE"), primary_key=True)
    user_id: Mapped[int] = mapped_column(ID_TYPE, ForeignKey("usuarios.id", ondelete="CASCADE"), primary_key=True)


class DiaryTask(Base):
    __tablename__ = "diarios_tarefas"
    diary_id: Mapped[int] = mapped_column(ID_TYPE, ForeignKey("diarios_bordo.id", ondelete="CASCADE"), primary_key=True)
    task_id: Mapped[int] = mapped_column(ID_TYPE, ForeignKey("tarefas.id", ondelete="RESTRICT"), primary_key=True)


class Client(Base):
    __tablename__ = "clientes"
    id: Mapped[int] = mapped_column(ID_TYPE, primary_key=True, autoincrement=True)
    name: Mapped[str] = mapped_column("nome", String(180), nullable=False, index=True)
    trade_name: Mapped[str | None] = mapped_column("nome_fantasia", String(180))
    document: Mapped[str | None] = mapped_column("documento", String(14), unique=True)
    email: Mapped[str | None] = mapped_column(String(255))
    phone: Mapped[str | None] = mapped_column("telefone", String(30))
    website: Mapped[str | None] = mapped_column(String(255))
    postal_code: Mapped[str | None] = mapped_column("cep", String(12))
    address: Mapped[str | None] = mapped_column("endereco", String(255))
    address_number: Mapped[str | None] = mapped_column("numero", String(20))
    complement: Mapped[str | None] = mapped_column("complemento", String(100))
    district: Mapped[str | None] = mapped_column("bairro", String(100))
    city: Mapped[str | None] = mapped_column("cidade", String(120))
    state: Mapped[str | None] = mapped_column("uf", String(2))
    notes: Mapped[str | None] = mapped_column("observacoes", Text)
    is_active: Mapped[bool] = mapped_column("ativo", Boolean, nullable=False, default=True)
    created_at: Mapped[datetime] = mapped_column("criado_em", DateTime(timezone=True), server_default=func.now(), nullable=False)
    updated_at: Mapped[datetime] = mapped_column("atualizado_em", DateTime(timezone=True), server_default=func.now(), onupdate=func.now(), nullable=False)
    projects: Mapped[list["Project"]] = relationship(back_populates="client", lazy="selectin")
    contacts: Mapped[list["ClientContact"]] = relationship(back_populates="client", cascade="all, delete-orphan", order_by="ClientContact.name", lazy="selectin")
    assigned_users: Mapped[list[User]] = relationship(secondary="usuarios_clientes", back_populates="assigned_clients", lazy="selectin")


class ClientContact(Base):
    __tablename__ = "clientes_contatos"
    id: Mapped[int] = mapped_column(ID_TYPE, primary_key=True, autoincrement=True)
    client_id: Mapped[int] = mapped_column(ID_TYPE, ForeignKey("clientes.id", ondelete="CASCADE"), nullable=False, index=True)
    name: Mapped[str] = mapped_column("nome", String(150), nullable=False)
    position: Mapped[str | None] = mapped_column("cargo", String(100))
    email: Mapped[str | None] = mapped_column(String(255))
    phone: Mapped[str | None] = mapped_column("telefone", String(30))
    is_primary: Mapped[bool] = mapped_column("principal", Boolean, nullable=False, default=False)
    is_active: Mapped[bool] = mapped_column("ativo", Boolean, nullable=False, default=True)
    created_at: Mapped[datetime] = mapped_column("criado_em", DateTime(timezone=True), server_default=func.now(), nullable=False)
    client: Mapped[Client] = relationship(back_populates="contacts")


class Project(Base):
    __tablename__ = "projetos"
    id: Mapped[int] = mapped_column(ID_TYPE, primary_key=True, autoincrement=True)
    client_id: Mapped[int] = mapped_column(ID_TYPE, ForeignKey("clientes.id", ondelete="RESTRICT"), nullable=False, index=True)
    coordinator_id: Mapped[int | None] = mapped_column(ID_TYPE, ForeignKey("usuarios.id", ondelete="SET NULL"), index=True)
    internal_code: Mapped[str | None] = mapped_column("codigo_interno", String(50), unique=True)
    name: Mapped[str] = mapped_column("nome", String(180), nullable=False)
    description: Mapped[str | None] = mapped_column("descricao", Text)
    status: Mapped[str] = mapped_column("situacao", String(30), nullable=False, default="planejamento", index=True)
    start_date: Mapped[date | None] = mapped_column("data_inicio", Date)
    expected_end_date: Mapped[date | None] = mapped_column("data_previsao_termino", Date)
    actual_end_date: Mapped[date | None] = mapped_column("data_termino", Date)
    notes: Mapped[str | None] = mapped_column("observacoes", Text)
    is_active: Mapped[bool] = mapped_column("ativo", Boolean, nullable=False, default=True)
    created_at: Mapped[datetime] = mapped_column("criado_em", DateTime(timezone=True), server_default=func.now(), nullable=False)
    updated_at: Mapped[datetime] = mapped_column("atualizado_em", DateTime(timezone=True), server_default=func.now(), onupdate=func.now(), nullable=False)
    client: Mapped[Client] = relationship(back_populates="projects", lazy="joined")
    coordinator: Mapped[User | None] = relationship(foreign_keys=[coordinator_id], lazy="joined")
    tasks: Mapped[list["Task"]] = relationship(back_populates="project", lazy="selectin")
    diaries: Mapped[list["Diary"]] = relationship(back_populates="project", lazy="selectin")
    assigned_users: Mapped[list[User]] = relationship(secondary="usuarios_projetos", back_populates="assigned_projects", lazy="selectin")


class Task(Base):
    __tablename__ = "tarefas"
    __table_args__ = (Index("ix_tarefas_situacao_prazo", "situacao", "prazo"),)
    id: Mapped[int] = mapped_column(ID_TYPE, primary_key=True, autoincrement=True)
    project_id: Mapped[int] = mapped_column(ID_TYPE, ForeignKey("projetos.id", ondelete="RESTRICT"), nullable=False, index=True)
    responsible_id: Mapped[int | None] = mapped_column(ID_TYPE, ForeignKey("usuarios.id", ondelete="SET NULL"), index=True)
    created_by_id: Mapped[int] = mapped_column(ID_TYPE, ForeignKey("usuarios.id", ondelete="RESTRICT"), nullable=False)
    title: Mapped[str] = mapped_column("titulo", String(220), nullable=False)
    description: Mapped[str | None] = mapped_column("descricao", Text)
    status: Mapped[str] = mapped_column("situacao", String(30), nullable=False, default="aberta", index=True)
    priority: Mapped[str] = mapped_column("prioridade", String(20), nullable=False, default="media", index=True)
    due_date: Mapped[date | None] = mapped_column("prazo", Date, index=True)
    completion_percentage: Mapped[int] = mapped_column("percentual_concluido", Integer, nullable=False, default=0)
    completed_at: Mapped[datetime | None] = mapped_column("concluido_em", DateTime(timezone=True))
    created_at: Mapped[datetime] = mapped_column("criado_em", DateTime(timezone=True), server_default=func.now(), nullable=False)
    updated_at: Mapped[datetime] = mapped_column("atualizado_em", DateTime(timezone=True), server_default=func.now(), onupdate=func.now(), nullable=False)
    project: Mapped[Project] = relationship(back_populates="tasks", lazy="joined")
    responsible: Mapped[User | None] = relationship(foreign_keys=[responsible_id], lazy="joined")
    created_by: Mapped[User] = relationship(foreign_keys=[created_by_id])
    participants: Mapped[list[User]] = relationship(secondary="tarefas_participantes", lazy="selectin")
    steps: Mapped[list["TaskStep"]] = relationship(back_populates="task", cascade="all, delete-orphan", order_by="TaskStep.position", lazy="selectin")
    comments: Mapped[list["TaskComment"]] = relationship(back_populates="task", cascade="all, delete-orphan", order_by="TaskComment.created_at", lazy="selectin")
    attachments: Mapped[list["TaskAttachment"]] = relationship(back_populates="task", cascade="all, delete-orphan", lazy="selectin")


class TaskStep(Base):
    __tablename__ = "tarefas_etapas"
    id: Mapped[int] = mapped_column(ID_TYPE, primary_key=True, autoincrement=True)
    task_id: Mapped[int] = mapped_column(ID_TYPE, ForeignKey("tarefas.id", ondelete="CASCADE"), nullable=False, index=True)
    title: Mapped[str] = mapped_column("titulo", String(220), nullable=False)
    position: Mapped[int] = mapped_column("ordem", Integer, nullable=False, default=0)
    is_completed: Mapped[bool] = mapped_column("concluida", Boolean, nullable=False, default=False)
    completed_at: Mapped[datetime | None] = mapped_column("concluida_em", DateTime(timezone=True))
    created_at: Mapped[datetime] = mapped_column("criado_em", DateTime(timezone=True), server_default=func.now(), nullable=False)
    task: Mapped[Task] = relationship(back_populates="steps")


class TaskComment(Base):
    __tablename__ = "tarefas_comentarios"
    id: Mapped[int] = mapped_column(ID_TYPE, primary_key=True, autoincrement=True)
    task_id: Mapped[int] = mapped_column(ID_TYPE, ForeignKey("tarefas.id", ondelete="CASCADE"), nullable=False, index=True)
    user_id: Mapped[int] = mapped_column(ID_TYPE, ForeignKey("usuarios.id", ondelete="RESTRICT"), nullable=False)
    content: Mapped[str] = mapped_column("conteudo", Text, nullable=False)
    created_at: Mapped[datetime] = mapped_column("criado_em", DateTime(timezone=True), server_default=func.now(), nullable=False)
    task: Mapped[Task] = relationship(back_populates="comments")
    user: Mapped[User] = relationship(lazy="joined")


class TaskAttachment(Base):
    __tablename__ = "tarefas_anexos"
    id: Mapped[int] = mapped_column(ID_TYPE, primary_key=True, autoincrement=True)
    task_id: Mapped[int] = mapped_column(ID_TYPE, ForeignKey("tarefas.id", ondelete="CASCADE"), nullable=False, index=True)
    uploaded_by_id: Mapped[int] = mapped_column(ID_TYPE, ForeignKey("usuarios.id", ondelete="RESTRICT"), nullable=False)
    original_name: Mapped[str] = mapped_column("nome_original", String(255), nullable=False)
    stored_name: Mapped[str] = mapped_column("nome_armazenado", String(255), nullable=False, unique=True)
    content_type: Mapped[str | None] = mapped_column("tipo_conteudo", String(120))
    size_bytes: Mapped[int] = mapped_column("tamanho_bytes", ID_TYPE, nullable=False)
    created_at: Mapped[datetime] = mapped_column("criado_em", DateTime(timezone=True), server_default=func.now(), nullable=False)
    task: Mapped[Task] = relationship(back_populates="attachments")
    uploaded_by: Mapped[User] = relationship(lazy="joined")


class Diary(Base):
    __tablename__ = "diarios_bordo"
    __table_args__ = (Index("ix_diarios_data_situacao", "data_atendimento", "situacao"),)
    id: Mapped[int] = mapped_column(ID_TYPE, primary_key=True, autoincrement=True)
    project_id: Mapped[int] = mapped_column(ID_TYPE, ForeignKey("projetos.id", ondelete="RESTRICT"), nullable=False, index=True)
    created_by_id: Mapped[int] = mapped_column(ID_TYPE, ForeignKey("usuarios.id", ondelete="RESTRICT"), nullable=False)
    service_date: Mapped[date] = mapped_column("data_atendimento", Date, nullable=False, index=True)
    service_type: Mapped[str] = mapped_column("tipo_atendimento", String(30), nullable=False, index=True)
    start_time: Mapped[time | None] = mapped_column("hora_inicio", Time)
    end_time: Mapped[time | None] = mapped_column("hora_termino", Time)
    location: Mapped[str | None] = mapped_column("local_canal", String(180))
    summary: Mapped[str | None] = mapped_column("resumo", Text)
    next_steps: Mapped[str | None] = mapped_column("proximos_passos", Text)
    status: Mapped[str] = mapped_column("situacao", String(20), nullable=False, default="rascunho", index=True)
    finalized_at: Mapped[datetime | None] = mapped_column("finalizado_em", DateTime(timezone=True))
    created_at: Mapped[datetime] = mapped_column("criado_em", DateTime(timezone=True), server_default=func.now(), nullable=False)
    updated_at: Mapped[datetime] = mapped_column("atualizado_em", DateTime(timezone=True), server_default=func.now(), onupdate=func.now(), nullable=False)
    project: Mapped[Project] = relationship(back_populates="diaries", lazy="joined")
    created_by: Mapped[User] = relationship(foreign_keys=[created_by_id], lazy="joined")
    participants: Mapped[list[User]] = relationship(secondary="diarios_participantes", lazy="selectin")
    related_tasks: Mapped[list[Task]] = relationship(secondary="diarios_tarefas", lazy="selectin")
    activities: Mapped[list["DiaryActivity"]] = relationship(
        back_populates="diary", cascade="all, delete-orphan", order_by="DiaryActivity.position", lazy="selectin"
    )

    @property
    def code(self) -> str:
        return f"DB-{self.service_date.year}-{self.id:06d}"


class DiaryActivity(Base):
    __tablename__ = "diarios_atividades"
    id: Mapped[int] = mapped_column(ID_TYPE, primary_key=True, autoincrement=True)
    diary_id: Mapped[int] = mapped_column(ID_TYPE, ForeignKey("diarios_bordo.id", ondelete="CASCADE"), nullable=False, index=True)
    title: Mapped[str] = mapped_column("titulo", String(220), nullable=False)
    description: Mapped[str | None] = mapped_column("descricao", Text)
    position: Mapped[int] = mapped_column("ordem", Integer, nullable=False, default=0)
    created_at: Mapped[datetime] = mapped_column("criado_em", DateTime(timezone=True), server_default=func.now(), nullable=False)
    diary: Mapped[Diary] = relationship(back_populates="activities")
