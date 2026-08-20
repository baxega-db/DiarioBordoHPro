from datetime import datetime

from sqlalchemy import JSON, BigInteger, Boolean, DateTime, ForeignKey, Index, Integer, String, Text, func
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.db.base import Base


# MariaDB usa BIGINT. O variant preserva autoincremento nos testes com SQLite,
# onde a chave primária precisa ser declarada como INTEGER.
ID_TYPE = BigInteger().with_variant(Integer, "sqlite")


class UserRole(Base):
    __tablename__ = "usuarios_perfis"
    user_id: Mapped[int] = mapped_column(ID_TYPE, ForeignKey("usuarios.id", ondelete="CASCADE"), primary_key=True)
    role_id: Mapped[int] = mapped_column(ID_TYPE, ForeignKey("perfis.id", ondelete="CASCADE"), primary_key=True)


class RolePermission(Base):
    __tablename__ = "perfis_permissoes"
    role_id: Mapped[int] = mapped_column(ID_TYPE, ForeignKey("perfis.id", ondelete="CASCADE"), primary_key=True)
    permission_id: Mapped[int] = mapped_column(ID_TYPE, ForeignKey("permissoes.id", ondelete="CASCADE"), primary_key=True)


class UserClient(Base):
    __tablename__ = "usuarios_clientes"
    user_id: Mapped[int] = mapped_column(ID_TYPE, ForeignKey("usuarios.id", ondelete="CASCADE"), primary_key=True)
    client_id: Mapped[int] = mapped_column(ID_TYPE, ForeignKey("clientes.id", ondelete="CASCADE"), primary_key=True)


class UserProject(Base):
    __tablename__ = "usuarios_projetos"
    user_id: Mapped[int] = mapped_column(ID_TYPE, ForeignKey("usuarios.id", ondelete="CASCADE"), primary_key=True)
    project_id: Mapped[int] = mapped_column(ID_TYPE, ForeignKey("projetos.id", ondelete="CASCADE"), primary_key=True)


class User(Base):
    __tablename__ = "usuarios"
    id: Mapped[int] = mapped_column(ID_TYPE, primary_key=True, autoincrement=True)
    name: Mapped[str] = mapped_column("nome", String(150), nullable=False)
    email: Mapped[str] = mapped_column(String(255), nullable=False, unique=True, index=True)
    password_hash: Mapped[str] = mapped_column("senha_hash", String(255), nullable=False)
    is_active: Mapped[bool] = mapped_column("ativo", Boolean, nullable=False, default=True)
    must_change_password: Mapped[bool] = mapped_column("deve_trocar_senha", Boolean, nullable=False, default=True)
    last_login_at: Mapped[datetime | None] = mapped_column("ultimo_login_em", DateTime(timezone=True))
    created_at: Mapped[datetime] = mapped_column("criado_em", DateTime(timezone=True), server_default=func.now(), nullable=False)
    updated_at: Mapped[datetime] = mapped_column("atualizado_em", DateTime(timezone=True), server_default=func.now(), onupdate=func.now(), nullable=False)
    roles: Mapped[list["Role"]] = relationship(secondary="usuarios_perfis", back_populates="users", lazy="selectin")
    assigned_clients: Mapped[list["Client"]] = relationship(secondary="usuarios_clientes", back_populates="assigned_users", lazy="selectin")
    assigned_projects: Mapped[list["Project"]] = relationship(secondary="usuarios_projetos", back_populates="assigned_users", lazy="selectin")

    @property
    def permission_codes(self) -> set[str]:
        return {permission.code for role in self.roles for permission in role.permissions}

    @property
    def is_administrator(self) -> bool:
        return any(role.code == "administrador" for role in self.roles)

    @property
    def is_implantador(self) -> bool:
        return any(role.code == "implantador" for role in self.roles)


class Role(Base):
    __tablename__ = "perfis"
    id: Mapped[int] = mapped_column(ID_TYPE, primary_key=True, autoincrement=True)
    name: Mapped[str] = mapped_column("nome", String(80), nullable=False)
    code: Mapped[str] = mapped_column("codigo", String(80), nullable=False, unique=True)
    description: Mapped[str | None] = mapped_column("descricao", String(255))
    is_system: Mapped[bool] = mapped_column("sistema", Boolean, nullable=False, default=True)
    users: Mapped[list[User]] = relationship(secondary="usuarios_perfis", back_populates="roles")
    permissions: Mapped[list["Permission"]] = relationship(secondary="perfis_permissoes", back_populates="roles", lazy="selectin")


class Permission(Base):
    __tablename__ = "permissoes"
    id: Mapped[int] = mapped_column(ID_TYPE, primary_key=True, autoincrement=True)
    code: Mapped[str] = mapped_column("codigo", String(120), nullable=False, unique=True)
    description: Mapped[str] = mapped_column("descricao", String(255), nullable=False)
    roles: Mapped[list[Role]] = relationship(secondary="perfis_permissoes", back_populates="permissions")


class RefreshToken(Base):
    __tablename__ = "refresh_tokens"
    id: Mapped[int] = mapped_column(ID_TYPE, primary_key=True, autoincrement=True)
    user_id: Mapped[int] = mapped_column(ID_TYPE, ForeignKey("usuarios.id", ondelete="CASCADE"), nullable=False, index=True)
    token_id: Mapped[str] = mapped_column(String(36), nullable=False, unique=True)
    token_hash: Mapped[str] = mapped_column(String(64), nullable=False, unique=True)
    expires_at: Mapped[datetime] = mapped_column("expira_em", DateTime(timezone=True), nullable=False)
    revoked_at: Mapped[datetime | None] = mapped_column("revogado_em", DateTime(timezone=True))
    created_at: Mapped[datetime] = mapped_column("criado_em", DateTime(timezone=True), server_default=func.now(), nullable=False)
    user: Mapped[User] = relationship()


class PasswordResetToken(Base):
    __tablename__ = "recuperacoes_senha"
    id: Mapped[int] = mapped_column(ID_TYPE, primary_key=True, autoincrement=True)
    user_id: Mapped[int] = mapped_column(ID_TYPE, ForeignKey("usuarios.id", ondelete="CASCADE"), nullable=False, index=True)
    token_hash: Mapped[str] = mapped_column(String(64), nullable=False, unique=True)
    expires_at: Mapped[datetime] = mapped_column("expira_em", DateTime(timezone=True), nullable=False)
    used_at: Mapped[datetime | None] = mapped_column("utilizado_em", DateTime(timezone=True))
    created_at: Mapped[datetime] = mapped_column("criado_em", DateTime(timezone=True), server_default=func.now(), nullable=False)
    user: Mapped[User] = relationship()


class AuditLog(Base):
    __tablename__ = "logs_auditoria"
    __table_args__ = (
        Index("ix_auditoria_entidade_registro", "entidade", "registro_id"),
    )
    id: Mapped[int] = mapped_column(ID_TYPE, primary_key=True, autoincrement=True)
    user_id: Mapped[int | None] = mapped_column(ID_TYPE, ForeignKey("usuarios.id", ondelete="SET NULL"), index=True)
    action: Mapped[str] = mapped_column("acao", String(120), nullable=False)
    entity: Mapped[str] = mapped_column("entidade", String(120), nullable=False)
    record_id: Mapped[str | None] = mapped_column("registro_id", String(64))
    old_values: Mapped[dict | None] = mapped_column("valores_anteriores", JSON)
    new_values: Mapped[dict | None] = mapped_column("valores_novos", JSON)
    justification: Mapped[str | None] = mapped_column("justificativa", Text)
    ip_address: Mapped[str | None] = mapped_column("endereco_ip", String(45))
    user_agent: Mapped[str | None] = mapped_column("agente_usuario", String(500))
    created_at: Mapped[datetime] = mapped_column("criado_em", DateTime(timezone=True), server_default=func.now(), nullable=False, index=True)
