from fastapi import APIRouter

from app.api.routes import auth, clients, diaries, health, projects, tasks, users

api_router = APIRouter()
api_router.include_router(health.router, tags=["Saúde"])
api_router.include_router(auth.router, prefix="/auth", tags=["Autenticação"])
api_router.include_router(users.router, prefix="/users", tags=["Usuários"])
api_router.include_router(clients.router, prefix="/clients", tags=["Clientes"])
api_router.include_router(projects.router, prefix="/projects", tags=["Projetos"])
api_router.include_router(diaries.router, prefix="/diaries", tags=["Diários de bordo"])
api_router.include_router(tasks.router, prefix="/tasks", tags=["Tarefas"])
