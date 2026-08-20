import re
from datetime import date, datetime, time
from typing import Literal

from pydantic import BaseModel, ConfigDict, EmailStr, Field, field_validator

TaskStatus = Literal["aberta", "em_andamento", "aguardando", "bloqueada", "concluida", "cancelada"]
TaskPriority = Literal["baixa", "media", "alta", "critica"]
ProjectStatus = Literal["planejamento", "em_andamento", "pausado", "concluido", "cancelado"]
DiaryStatus = Literal["rascunho", "finalizado"]
ServiceType = Literal["presencial", "remoto", "reuniao_interna", "treinamento"]
BRAZILIAN_STATES = {"AC", "AL", "AP", "AM", "BA", "CE", "DF", "ES", "GO", "MA", "MT", "MS", "MG", "PA", "PB", "PR", "PE", "PI", "RJ", "RN", "RS", "RO", "RR", "SC", "SP", "SE", "TO"}


def normalize_cnpj(value: str | None) -> str | None:
    if value is None or not str(value).strip():
        return None
    digits = re.sub(r"\D", "", str(value))
    if len(digits) != 14:
        raise ValueError("O CNPJ deve possuir exatamente 14 números")
    return digits


def normalize_state(value: str | None) -> str | None:
    if value is None or not value.strip():
        return None
    state = value.strip().upper()
    if state not in BRAZILIAN_STATES:
        raise ValueError("UF inválida")
    return state


class UserSummary(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    id: int
    name: str
    email: str


class ClientBase(BaseModel):
    name: str = Field(min_length=2, max_length=180)
    trade_name: str | None = Field(default=None, max_length=180)
    document: str | None = Field(default=None, max_length=14)
    email: EmailStr | None = None
    phone: str | None = Field(default=None, max_length=30)
    website: str | None = Field(default=None, max_length=255)
    postal_code: str | None = Field(default=None, max_length=12)
    address: str | None = Field(default=None, max_length=255)
    address_number: str | None = Field(default=None, max_length=20)
    complement: str | None = Field(default=None, max_length=100)
    district: str | None = Field(default=None, max_length=100)
    city: str | None = Field(default=None, max_length=120)
    state: str | None = Field(default=None, min_length=2, max_length=2)
    notes: str | None = None

    _normalize_document = field_validator("document", mode="before")(normalize_cnpj)
    _normalize_state = field_validator("state", mode="before")(normalize_state)


class ClientCreate(ClientBase):
    pass


class ClientUpdate(BaseModel):
    name: str | None = Field(default=None, min_length=2, max_length=180)
    trade_name: str | None = Field(default=None, max_length=180)
    document: str | None = Field(default=None, max_length=14)
    email: EmailStr | None = None
    phone: str | None = Field(default=None, max_length=30)
    website: str | None = Field(default=None, max_length=255)
    postal_code: str | None = Field(default=None, max_length=12)
    address: str | None = Field(default=None, max_length=255)
    address_number: str | None = Field(default=None, max_length=20)
    complement: str | None = Field(default=None, max_length=100)
    district: str | None = Field(default=None, max_length=100)
    city: str | None = Field(default=None, max_length=120)
    state: str | None = Field(default=None, min_length=2, max_length=2)
    notes: str | None = None
    is_active: bool | None = None

    _normalize_document = field_validator("document", mode="before")(normalize_cnpj)
    _normalize_state = field_validator("state", mode="before")(normalize_state)


class ClientContactCreate(BaseModel):
    name: str = Field(min_length=2, max_length=150)
    position: str | None = Field(default=None, max_length=100)
    email: EmailStr | None = None
    phone: str | None = Field(default=None, max_length=30)
    is_primary: bool = False


class ClientContactUpdate(BaseModel):
    name: str | None = Field(default=None, min_length=2, max_length=150)
    position: str | None = Field(default=None, max_length=100)
    email: EmailStr | None = None
    phone: str | None = Field(default=None, max_length=30)
    is_primary: bool | None = None
    is_active: bool | None = None


class ClientContactResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    id: int
    name: str
    position: str | None
    email: EmailStr | None
    phone: str | None
    is_primary: bool
    is_active: bool


class ClientResponse(ClientBase):
    model_config = ConfigDict(from_attributes=True)
    id: int
    is_active: bool
    contacts: list[ClientContactResponse] = Field(default_factory=list)
    project_count: int = 0
    open_task_count: int = 0


class ClientSummary(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    id: int
    name: str
    trade_name: str | None
    document: str | None


class ProjectCreate(BaseModel):
    client_id: int
    coordinator_id: int | None = None
    internal_code: str | None = Field(default=None, max_length=50)
    name: str = Field(min_length=2, max_length=180)
    description: str | None = None
    status: ProjectStatus = "planejamento"
    start_date: date | None = None
    expected_end_date: date | None = None
    actual_end_date: date | None = None
    notes: str | None = None


class ProjectUpdate(BaseModel):
    client_id: int | None = None
    coordinator_id: int | None = None
    internal_code: str | None = Field(default=None, max_length=50)
    name: str | None = Field(default=None, min_length=2, max_length=180)
    description: str | None = None
    status: ProjectStatus | None = None
    start_date: date | None = None
    expected_end_date: date | None = None
    actual_end_date: date | None = None
    notes: str | None = None
    is_active: bool | None = None


class ProjectResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    id: int
    client_id: int
    coordinator_id: int | None
    internal_code: str | None
    name: str
    description: str | None
    status: str
    start_date: date | None
    expected_end_date: date | None
    actual_end_date: date | None
    notes: str | None
    is_active: bool
    client: ClientSummary
    coordinator: UserSummary | None
    task_count: int = 0
    open_task_count: int = 0
    completion_percentage: int = 0


class TaskStepCreate(BaseModel):
    title: str = Field(min_length=2, max_length=220)
    position: int | None = Field(default=None, ge=0)


class TaskStepUpdate(BaseModel):
    title: str | None = Field(default=None, min_length=2, max_length=220)
    is_completed: bool | None = None


class TaskStepResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    id: int
    title: str
    position: int
    is_completed: bool
    completed_at: datetime | None


class TaskCommentCreate(BaseModel):
    content: str = Field(min_length=1, max_length=5000)


class TaskCommentResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    id: int
    content: str
    created_at: datetime
    user: UserSummary


class TaskAttachmentResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    id: int
    original_name: str
    content_type: str | None
    size_bytes: int
    created_at: datetime
    uploaded_by: UserSummary


class TaskCreate(BaseModel):
    project_id: int
    title: str = Field(min_length=3, max_length=220)
    description: str | None = None
    responsible_id: int | None
    participant_ids: list[int] = Field(default_factory=list)
    status: TaskStatus = "aberta"
    priority: TaskPriority = "media"
    due_date: date | None = None
    completion_percentage: int = Field(default=0, ge=0, le=100)
    steps: list[TaskStepCreate] = Field(default_factory=list)


class TaskUpdate(BaseModel):
    project_id: int | None = None
    title: str | None = Field(default=None, min_length=3, max_length=220)
    description: str | None = None
    responsible_id: int | None = None
    participant_ids: list[int] | None = None
    status: TaskStatus | None = None
    priority: TaskPriority | None = None
    due_date: date | None = None
    completion_percentage: int | None = Field(default=None, ge=0, le=100)


class TaskResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    id: int
    project_id: int
    title: str
    description: str | None
    status: str
    priority: str
    due_date: date | None
    completion_percentage: int
    completed_at: datetime | None
    created_at: datetime
    updated_at: datetime
    project: ProjectResponse
    responsible: UserSummary | None
    participants: list[UserSummary]
    steps: list[TaskStepResponse]
    comments: list[TaskCommentResponse]
    attachments: list[TaskAttachmentResponse]


class DiaryActivityInput(BaseModel):
    title: str = Field(min_length=2, max_length=220)
    description: str | None = None


class DiaryActivityResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    id: int
    title: str
    description: str | None
    position: int


class DiaryTaskSummary(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    id: int
    title: str
    status: str
    priority: str
    due_date: date | None
    completion_percentage: int
    responsible: UserSummary | None


class DiaryCreate(BaseModel):
    project_id: int
    service_date: date
    service_type: ServiceType
    start_time: time | None = None
    end_time: time | None = None
    location: str | None = Field(default=None, max_length=180)
    summary: str | None = None
    next_steps: str | None = None
    participant_ids: list[int] = Field(default_factory=list)
    task_ids: list[int] = Field(default_factory=list)
    activities: list[DiaryActivityInput] = Field(default_factory=list)


class DiaryUpdate(BaseModel):
    project_id: int | None = None
    service_date: date | None = None
    service_type: ServiceType | None = None
    start_time: time | None = None
    end_time: time | None = None
    location: str | None = Field(default=None, max_length=180)
    summary: str | None = None
    next_steps: str | None = None
    participant_ids: list[int] | None = None
    task_ids: list[int] | None = None
    activities: list[DiaryActivityInput] | None = None


class DiaryResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    id: int
    code: str
    project_id: int
    service_date: date
    service_type: str
    start_time: time | None
    end_time: time | None
    location: str | None
    summary: str | None
    next_steps: str | None
    status: str
    finalized_at: datetime | None
    created_at: datetime
    updated_at: datetime
    project: ProjectResponse
    created_by: UserSummary
    participants: list[UserSummary]
    related_tasks: list[DiaryTaskSummary]
    activities: list[DiaryActivityResponse]
