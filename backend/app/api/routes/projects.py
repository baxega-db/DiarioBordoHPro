from datetime import date

from fastapi import APIRouter, Depends, HTTPException, Query, Request, status
from sqlalchemy import or_, select
from sqlalchemy.orm import Session

from app.api.deps import require_permissions, scope_projects
from app.db.session import get_db
from app.models.identity import AuditLog, User
from app.models.operations import Client, Project
from app.schemas.operations import ProjectCreate, ProjectResponse, ProjectUpdate

router = APIRouter()
OPEN_TASK_STATUSES = {"aberta", "em_andamento", "aguardando", "bloqueada"}


def get_project_or_404(db: Session, project_id: int, current_user: User) -> Project:
    query = scope_projects(select(Project).where(Project.id == project_id), current_user)
    project = db.scalar(query.execution_options(populate_existing=True))
    if project is None: raise HTTPException(status_code=404, detail="Projeto não encontrado")
    return project


def serialize_project(project: Project) -> ProjectResponse:
    data = ProjectResponse.model_validate(project).model_dump()
    data["task_count"] = len(project.tasks)
    active = [task for task in project.tasks if task.status != "cancelada"]
    data["open_task_count"] = sum(task.status in OPEN_TASK_STATUSES for task in project.tasks)
    data["completion_percentage"] = round(sum(task.completion_percentage for task in active) / len(active)) if active else 0
    return ProjectResponse(**data)


def validate_user(db: Session, user_id: int | None) -> User | None:
    if user_id is None: return None
    user = db.get(User, user_id)
    if user is None or not user.is_active: raise HTTPException(status_code=422, detail="Responsável pelo projeto inválido")
    return user


@router.get("", response_model=list[ProjectResponse])
def list_projects(client_id: int | None = None, search: str | None = Query(default=None, max_length=120), include_inactive: bool = False, db: Session = Depends(get_db), current_user: User = Depends(require_permissions("projects.read"))):
    query = scope_projects(select(Project), current_user).order_by(Project.name)
    if not include_inactive: query = query.where(Project.is_active.is_(True))
    if client_id is not None: query = query.where(Project.client_id == client_id)
    if search:
        term = f"%{search.strip()}%"
        query = query.join(Project.client).where(or_(Project.name.ilike(term), Project.internal_code.ilike(term), Client.name.ilike(term)))
    return [serialize_project(project) for project in db.scalars(query).unique()]


@router.get("/{project_id}", response_model=ProjectResponse)
def get_project(project_id: int, db: Session = Depends(get_db), current_user: User = Depends(require_permissions("projects.read"))):
    return serialize_project(get_project_or_404(db, project_id, current_user))


@router.post("", response_model=ProjectResponse, status_code=status.HTTP_201_CREATED)
def create_project(payload: ProjectCreate, request: Request, db: Session = Depends(get_db), current_user: User = Depends(require_permissions("projects.manage"))):
    client = db.get(Client, payload.client_id)
    if client is None or not client.is_active: raise HTTPException(status_code=422, detail="Cliente inválido")
    if payload.internal_code and db.scalar(select(Project.id).where(Project.internal_code == payload.internal_code.strip())): raise HTTPException(status_code=409, detail="Já existe um projeto com este código interno")
    data = payload.model_dump(exclude={"coordinator_id"}); data["internal_code"] = payload.internal_code.strip() if payload.internal_code else None
    project = Project(**data, coordinator=validate_user(db, payload.coordinator_id))
    db.add(project); db.flush()
    db.add(AuditLog(user_id=current_user.id, action="projects.create", entity="projetos", record_id=str(project.id), new_values={"name": project.name, "client_id": project.client_id, "coordinator_id": project.coordinator_id}, ip_address=request.client.host if request.client else None))
    project_id = project.id; db.commit()
    return serialize_project(get_project_or_404(db, project_id, current_user))


@router.patch("/{project_id}", response_model=ProjectResponse)
def update_project(project_id: int, payload: ProjectUpdate, request: Request, db: Session = Depends(get_db), current_user: User = Depends(require_permissions("projects.manage"))):
    project = get_project_or_404(db, project_id, current_user); fields = payload.model_fields_set
    data = payload.model_dump(exclude={"coordinator_id"}, exclude_unset=True)
    if "client_id" in fields:
        client = db.get(Client, payload.client_id)
        if client is None or not client.is_active: raise HTTPException(status_code=422, detail="Cliente inválido")
    if "internal_code" in fields and payload.internal_code:
        code = payload.internal_code.strip()
        if db.scalar(select(Project.id).where(Project.internal_code == code, Project.id != project_id)): raise HTTPException(status_code=409, detail="Já existe um projeto com este código interno")
        data["internal_code"] = code
    if "coordinator_id" in fields: project.coordinator = validate_user(db, payload.coordinator_id)
    for key, value in data.items(): setattr(project, key, value)
    if project.status == "concluido" and project.actual_end_date is None: project.actual_end_date = date.today()
    db.add(AuditLog(user_id=current_user.id, action="projects.update", entity="projetos", record_id=str(project.id), new_values={key: str(value) if value is not None else None for key, value in payload.model_dump(exclude_unset=True).items()}, ip_address=request.client.host if request.client else None)); db.commit()
    return serialize_project(get_project_or_404(db, project.id, current_user))


@router.delete("/{project_id}", status_code=status.HTTP_204_NO_CONTENT)
def deactivate_project(project_id: int, request: Request, db: Session = Depends(get_db), current_user: User = Depends(require_permissions("projects.manage"))):
    project = get_project_or_404(db, project_id, current_user); project.is_active = False
    db.add(AuditLog(user_id=current_user.id, action="projects.deactivate", entity="projetos", record_id=str(project.id), ip_address=request.client.host if request.client else None)); db.commit()
