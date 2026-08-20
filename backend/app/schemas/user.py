from datetime import datetime

from pydantic import BaseModel, ConfigDict, EmailStr, Field


class RoleSummary(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    code: str
    name: str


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


class UserCreate(BaseModel):
    name: str = Field(min_length=3, max_length=150)
    email: EmailStr
    password: str = Field(min_length=12, max_length=128)
    role_codes: list[str] = Field(min_length=1)


class PasswordChange(BaseModel):
    current_password: str
    new_password: str = Field(min_length=12, max_length=128)
