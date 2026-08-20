import uuid
from datetime import UTC, datetime
from pathlib import Path

from fastapi import APIRouter, Depends, File, HTTPException, Request, UploadFile, status
from fastapi.responses import FileResponse
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.api.deps import can_access_project, require_permissions, scope_projects
from app.core.config import settings
from app.db.session import get_db
from app.models.identity import AuditLog, User
from app.models.operations import Project, Task, TaskAttachment, TaskComment, TaskStep
from app.schemas.operations import (
    TaskAttachmentResponse, TaskCommentCreate, TaskCommentResponse, TaskCreate, TaskResponse,
    TaskStepCreate, TaskStepResponse, TaskStepUpdate, TaskUpdate,
)

router = APIRouter()
VALID_STATUSES = {"aberta", "em_andamento", "aguardando", "bloqueada", "concluida", "cancelada"}


def get_task_or_404(db: Session, task_id: int, current_user: User) -> Task:
    task = db.scalar(select(Task).where(Task.id == task_id).execution_options(populate_existing=True))
    if task is None or not can_access_project(db, current_user, task.project_id):
        raise HTTPException(status_code=404, detail="Tarefa não encontrada")
    return task


def load_users(db: Session, ids: list[int]) -> list[User]:
    unique_ids = list(dict.fromkeys(ids))
    users = list(db.scalars(select(User).where(User.id.in_(unique_ids), User.is_active.is_(True)))) if unique_ids else []
    if len(users) != len(unique_ids):
        raise HTTPException(status_code=422, detail="Um ou mais usuários informados são inválidos")
    return users


def recalculate_progress(task: Task) -> None:
    if task.steps:
        task.completion_percentage = round(sum(bool(step.is_completed) for step in task.steps) * 100 / len(task.steps))
    if task.status == "concluida":
        task.completion_percentage = 100
        task.completed_at = task.completed_at or datetime.now(UTC)
    elif task.completed_at is not None:
        task.completed_at = None


@router.get("", response_model=list[TaskResponse])
def list_tasks(
    project_id: int | None = None, responsible_id: int | None = None, task_status: str | None = None,
    db: Session = Depends(get_db), current_user: User = Depends(require_permissions("tasks.read")),
):
    accessible_project_ids = scope_projects(select(Project.id), current_user)
    query = select(Task).where(Task.project_id.in_(accessible_project_ids)).order_by(Task.created_at.desc())
    if project_id is not None:
        query = query.where(Task.project_id == project_id)
    if responsible_id is not None:
        query = query.where(Task.responsible_id == responsible_id)
    if task_status:
        if task_status not in VALID_STATUSES:
            raise HTTPException(status_code=422, detail="Situação inválida")
        query = query.where(Task.status == task_status)
    return list(db.scalars(query.execution_options(populate_existing=True)).unique())


@router.get("/{task_id}", response_model=TaskResponse)
def get_task(task_id: int, db: Session = Depends(get_db), current_user: User = Depends(require_permissions("tasks.read"))):
    return get_task_or_404(db, task_id, current_user)


@router.post("", response_model=TaskResponse, status_code=status.HTTP_201_CREATED)
def create_task(payload: TaskCreate, request: Request, db: Session = Depends(get_db), current_user: User = Depends(require_permissions("tasks.create"))):
    project = db.get(Project, payload.project_id)
    if project is None or not project.is_active or not can_access_project(db, current_user, project.id):
        raise HTTPException(status_code=422, detail="Projeto inválido")
    responsible = load_users(db, [payload.responsible_id])[0] if payload.responsible_id is not None else None
    participants = load_users(db, payload.participant_ids)
    task = Task(
        project_id=payload.project_id, created_by_id=current_user.id, title=payload.title.strip(),
        description=payload.description, responsible=responsible, participants=participants, status=payload.status,
        priority=payload.priority, due_date=payload.due_date, completion_percentage=payload.completion_percentage,
    )
    task.steps = [TaskStep(title=step.title.strip(), position=step.position if step.position is not None else index) for index, step in enumerate(payload.steps)]
    recalculate_progress(task)
    db.add(task)
    db.flush()
    db.add(AuditLog(user_id=current_user.id, action="tasks.create", entity="tarefas", record_id=str(task.id), new_values={"title": task.title, "responsible_id": task.responsible_id, "status": task.status}, ip_address=request.client.host if request.client else None))
    task_id = task.id
    db.commit()
    return get_task_or_404(db, task_id, current_user)


@router.patch("/{task_id}", response_model=TaskResponse)
def update_task(task_id: int, payload: TaskUpdate, request: Request, db: Session = Depends(get_db), current_user: User = Depends(require_permissions("tasks.update"))):
    task = get_task_or_404(db, task_id, current_user)
    fields = payload.model_fields_set
    data = payload.model_dump(exclude={"participant_ids"}, exclude_unset=True)
    if "project_id" in fields:
        project = db.get(Project, payload.project_id)
        if project is None or not project.is_active or not can_access_project(db, current_user, project.id):
            raise HTTPException(status_code=422, detail="Projeto inválido")
    if "responsible_id" in fields:
        task.responsible = load_users(db, [payload.responsible_id])[0] if payload.responsible_id is not None else None
        data.pop("responsible_id", None)
    if "participant_ids" in fields:
        task.participants = load_users(db, payload.participant_ids or [])
    for key, value in data.items():
        setattr(task, key, value)
    recalculate_progress(task)
    db.add(AuditLog(user_id=current_user.id, action="tasks.update", entity="tarefas", record_id=str(task.id), new_values={key: str(value) if value is not None else None for key, value in payload.model_dump(exclude_unset=True).items()}, ip_address=request.client.host if request.client else None))
    db.commit()
    return get_task_or_404(db, task.id, current_user)


@router.post("/{task_id}/steps", response_model=TaskStepResponse, status_code=status.HTTP_201_CREATED)
def add_step(task_id: int, payload: TaskStepCreate, db: Session = Depends(get_db), current_user: User = Depends(require_permissions("tasks.update"))):
    task = get_task_or_404(db, task_id, current_user)
    position = payload.position if payload.position is not None else len(task.steps)
    step = TaskStep(task_id=task.id, title=payload.title.strip(), position=position)
    db.add(step)
    db.flush()
    task.steps.append(step)
    recalculate_progress(task)
    db.commit()
    db.refresh(step)
    return step


@router.patch("/{task_id}/steps/{step_id}", response_model=TaskStepResponse)
def update_step(task_id: int, step_id: int, payload: TaskStepUpdate, db: Session = Depends(get_db), current_user: User = Depends(require_permissions("tasks.update"))):
    task = get_task_or_404(db, task_id, current_user)
    step = next((item for item in task.steps if item.id == step_id), None)
    if step is None:
        raise HTTPException(status_code=404, detail="Etapa não encontrada")
    if payload.title is not None:
        step.title = payload.title.strip()
    if payload.is_completed is not None:
        step.is_completed = payload.is_completed
        step.completed_at = datetime.now(UTC) if payload.is_completed else None
    recalculate_progress(task)
    db.commit()
    db.refresh(step)
    return step


@router.post("/{task_id}/comments", response_model=TaskCommentResponse, status_code=status.HTTP_201_CREATED)
def add_comment(task_id: int, payload: TaskCommentCreate, db: Session = Depends(get_db), current_user: User = Depends(require_permissions("tasks.update"))):
    get_task_or_404(db, task_id, current_user)
    comment = TaskComment(task_id=task_id, user_id=current_user.id, content=payload.content.strip())
    db.add(comment)
    db.commit()
    db.refresh(comment)
    return comment


@router.post("/{task_id}/attachments", response_model=TaskAttachmentResponse, status_code=status.HTTP_201_CREATED)
async def upload_attachment(task_id: int, file: UploadFile = File(...), db: Session = Depends(get_db), current_user: User = Depends(require_permissions("tasks.update"))):
    get_task_or_404(db, task_id, current_user)
    content = await file.read()
    if not content or len(content) > 10 * 1024 * 1024:
        raise HTTPException(status_code=422, detail="O anexo deve possuir entre 1 byte e 10 MB")
    original_name = Path(file.filename or "anexo").name[:255]
    suffix = Path(original_name).suffix[:15]
    stored_name = f"{uuid.uuid4().hex}{suffix}"
    upload_dir = Path(settings.uploads_dir)
    upload_dir.mkdir(parents=True, exist_ok=True)
    (upload_dir / stored_name).write_bytes(content)
    attachment = TaskAttachment(task_id=task_id, uploaded_by_id=current_user.id, original_name=original_name, stored_name=stored_name, content_type=file.content_type, size_bytes=len(content))
    db.add(attachment)
    db.commit()
    db.refresh(attachment)
    return attachment


@router.get("/{task_id}/attachments/{attachment_id}")
def download_attachment(task_id: int, attachment_id: int, db: Session = Depends(get_db), current_user: User = Depends(require_permissions("tasks.read"))):
    get_task_or_404(db, task_id, current_user)
    attachment = db.scalar(select(TaskAttachment).where(TaskAttachment.id == attachment_id, TaskAttachment.task_id == task_id))
    if attachment is None:
        raise HTTPException(status_code=404, detail="Anexo não encontrado")
    path = Path(settings.uploads_dir) / attachment.stored_name
    if not path.is_file():
        raise HTTPException(status_code=404, detail="Arquivo não encontrado")
    return FileResponse(path, media_type=attachment.content_type, filename=attachment.original_name)
