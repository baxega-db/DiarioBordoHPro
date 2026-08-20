from datetime import datetime

from typing import Literal

from pydantic import BaseModel, ConfigDict, EmailStr, Field


class RoleSummary(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    code: str
    name: str


class AssignmentSummary(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    id: int
    name: str


class UserOption(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    id: int
    name: str
    email: str


class UserResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    id: int
    name: str
    # Registros legados podem usar domínios internos como .local. Novos
    # usuários continuam sendo validados por UserCreate com EmailStr.
    email: str
    is_active: bool
    must_change_password: bool
    last_login_at: datetime | None
    roles: list[RoleSummary]
    assigned_clients: list[AssignmentSummary] = Field(default_factory=list)
    assigned_projects: list[AssignmentSummary] = Field(default_factory=list)


class UserCreate(BaseModel):
    name: str = Field(min_length=3, max_length=150)
    email: EmailStr
    password: str = Field(min_length=12, max_length=128)
    role_codes: list[Literal["administrador", "implantador"]] = Field(min_length=1, max_length=1)
    client_ids: list[int] = Field(default_factory=list)
    project_ids: list[int] = Field(default_factory=list)


class UserUpdate(BaseModel):
    name: str | None = Field(default=None, min_length=3, max_length=150)
    email: EmailStr | None = None
    password: str | None = Field(default=None, min_length=12, max_length=128)
    role_codes: list[Literal["administrador", "implantador"]] | None = Field(default=None, min_length=1, max_length=1)
    client_ids: list[int] | None = None
    project_ids: list[int] | None = None
    is_active: bool | None = None


class PasswordChange(BaseModel):
    current_password: str
    new_password: str = Field(min_length=12, max_length=128)
