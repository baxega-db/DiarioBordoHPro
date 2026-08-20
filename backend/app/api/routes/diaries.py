from datetime import UTC, datetime

from fastapi import APIRouter, Depends, HTTPException, Request, status
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.api.deps import can_access_project, require_permissions, scope_projects
from app.db.session import get_db
from app.models.identity import AuditLog, User
from app.models.operations import Diary, DiaryActivity, Project, Task
from app.schemas.operations import DiaryCreate, DiaryResponse, DiaryUpdate

router = APIRouter()
VALID_STATUSES = {"rascunho", "finalizado"}
VALID_TYPES = {"presencial", "remoto", "reuniao_interna", "treinamento"}


def get_diary_or_404(db: Session, diary_id: int, current_user: User) -> Diary:
    diary = db.scalar(select(Diary).where(Diary.id == diary_id).execution_options(populate_existing=True))
    if diary is None or not can_access_project(db, current_user, diary.project_id):
        raise HTTPException(status_code=404, detail="Diário de bordo não encontrado")
    return diary


def validate_project(db: Session, project_id: int, current_user: User) -> Project:
    project = db.get(Project, project_id)
    if project is None or not project.is_active or not can_access_project(db, current_user, project_id):
        raise HTTPException(status_code=422, detail="Projeto inválido")
    return project


def load_users(db: Session, ids: list[int]) -> list[User]:
    unique_ids = list(dict.fromkeys(ids))
    users = list(db.scalars(select(User).where(User.id.in_(unique_ids), User.is_active.is_(True)))) if unique_ids else []
    if len(users) != len(unique_ids):
        raise HTTPException(status_code=422, detail="Um ou mais participantes são inválidos")
    return users


def load_tasks(db: Session, ids: list[int], project_id: int) -> list[Task]:
    unique_ids = list(dict.fromkeys(ids))
    tasks = list(db.scalars(select(Task).where(Task.id.in_(unique_ids)))) if unique_ids else []
    if len(tasks) != len(unique_ids) or any(task.project_id != project_id for task in tasks):
        raise HTTPException(status_code=422, detail="As tarefas relacionadas devem pertencer ao projeto selecionado")
    return tasks


def validate_times(start_time, end_time) -> None:
    if start_time is not None and end_time is not None and end_time <= start_time:
        raise HTTPException(status_code=422, detail="O horário de término deve ser posterior ao horário de início")


def audit(db: Session, request: Request, user: User, action: str, diary: Diary, values: dict | None = None) -> None:
    db.add(AuditLog(
        user_id=user.id, action=action, entity="diarios_bordo", record_id=str(diary.id),
        new_values=values, ip_address=request.client.host if request.client else None,
        user_agent=request.headers.get("user-agent", "")[:500] or None,
    ))


@router.get("", response_model=list[DiaryResponse])
def list_diaries(
    client_id: int | None = None, project_id: int | None = None, diary_status: str | None = None,
    service_type: str | None = None, db: Session = Depends(get_db),
    current_user: User = Depends(require_permissions("diaries.read")),
):
    accessible_project_ids = scope_projects(select(Project.id), current_user)
    query = select(Diary).join(Project).where(Diary.project_id.in_(accessible_project_ids)).order_by(Diary.service_date.desc(), Diary.id.desc())
    if client_id is not None:
        query = query.where(Project.client_id == client_id)
    if project_id is not None:
        query = query.where(Diary.project_id == project_id)
    if diary_status:
        if diary_status not in VALID_STATUSES:
            raise HTTPException(status_code=422, detail="Situação inválida")
        query = query.where(Diary.status == diary_status)
    if service_type:
        if service_type not in VALID_TYPES:
            raise HTTPException(status_code=422, detail="Tipo de atendimento inválido")
        query = query.where(Diary.service_type == service_type)
    return list(db.scalars(query.execution_options(populate_existing=True)).unique())


@router.get("/{diary_id}", response_model=DiaryResponse)
def get_diary(diary_id: int, db: Session = Depends(get_db), current_user: User = Depends(require_permissions("diaries.read"))):
    return get_diary_or_404(db, diary_id, current_user)


@router.post("", response_model=DiaryResponse, status_code=status.HTTP_201_CREATED)
def create_diary(
    payload: DiaryCreate, request: Request, db: Session = Depends(get_db),
    current_user: User = Depends(require_permissions("diaries.create")),
):
    validate_project(db, payload.project_id, current_user)
    validate_times(payload.start_time, payload.end_time)
    diary = Diary(
        project_id=payload.project_id, created_by_id=current_user.id, service_date=payload.service_date,
        service_type=payload.service_type, start_time=payload.start_time, end_time=payload.end_time,
        location=payload.location, summary=payload.summary, next_steps=payload.next_steps,
        participants=load_users(db, payload.participant_ids), related_tasks=load_tasks(db, payload.task_ids, payload.project_id),
    )
    diary.activities = [DiaryActivity(title=item.title.strip(), description=item.description, position=index) for index, item in enumerate(payload.activities)]
    db.add(diary)
    db.flush()
    audit(db, request, current_user, "diaries.create", diary, {"project_id": diary.project_id, "status": diary.status})
    diary_id = diary.id
    db.commit()
    return get_diary_or_404(db, diary_id, current_user)


@router.patch("/{diary_id}", response_model=DiaryResponse)
def update_diary(
    diary_id: int, payload: DiaryUpdate, request: Request, db: Session = Depends(get_db),
    current_user: User = Depends(require_permissions("diaries.update")),
):
    diary = get_diary_or_404(db, diary_id, current_user)
    if diary.status == "finalizado":
        raise HTTPException(status_code=409, detail="Reabra o diário antes de alterá-lo")
    fields = payload.model_fields_set
    data = payload.model_dump(exclude={"participant_ids", "task_ids", "activities"}, exclude_unset=True)
    target_project_id = payload.project_id if "project_id" in fields and payload.project_id is not None else diary.project_id
    if "project_id" in fields:
        validate_project(db, target_project_id, current_user)
    effective_start = payload.start_time if "start_time" in fields else diary.start_time
    effective_end = payload.end_time if "end_time" in fields else diary.end_time
    validate_times(effective_start, effective_end)
    for key, value in data.items():
        setattr(diary, key, value)
    if "participant_ids" in fields:
        diary.participants = load_users(db, payload.participant_ids or [])
    if "task_ids" in fields:
        diary.related_tasks = load_tasks(db, payload.task_ids or [], target_project_id)
    elif "project_id" in fields and any(task.project_id != target_project_id for task in diary.related_tasks):
        diary.related_tasks = []
    if "activities" in fields:
        diary.activities = [DiaryActivity(title=item.title.strip(), description=item.description, position=index) for index, item in enumerate(payload.activities or [])]
    audit(db, request, current_user, "diaries.update", diary, {key: str(value) if value is not None else None for key, value in payload.model_dump(exclude_unset=True).items()})
    db.commit()
    return get_diary_or_404(db, diary.id, current_user)


@router.post("/{diary_id}/finalize", response_model=DiaryResponse)
def finalize_diary(
    diary_id: int, request: Request, db: Session = Depends(get_db),
    current_user: User = Depends(require_permissions("diaries.finalize")),
):
    diary = get_diary_or_404(db, diary_id, current_user)
    if diary.status == "finalizado":
        return diary
    if not diary.activities:
        raise HTTPException(status_code=422, detail="Inclua ao menos uma atividade antes de finalizar")
    if not diary.summary or not diary.summary.strip():
        raise HTTPException(status_code=422, detail="Informe o resumo do atendimento antes de finalizar")
    diary.status = "finalizado"
    diary.finalized_at = datetime.now(UTC)
    audit(db, request, current_user, "diaries.finalize", diary, {"status": diary.status})
    db.commit()
    return get_diary_or_404(db, diary.id, current_user)


@router.post("/{diary_id}/reopen", response_model=DiaryResponse)
def reopen_diary(
    diary_id: int, request: Request, db: Session = Depends(get_db),
    current_user: User = Depends(require_permissions("diaries.reopen")),
):
    diary = get_diary_or_404(db, diary_id, current_user)
    diary.status = "rascunho"
    diary.finalized_at = None
    audit(db, request, current_user, "diaries.reopen", diary, {"status": diary.status})
    db.commit()
    return get_diary_or_404(db, diary.id, current_user)
