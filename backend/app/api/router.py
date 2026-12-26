from fastapi import APIRouter

from app.api.routes import executions, knowledge, system, workflows

api_router = APIRouter(prefix="/api")
api_router.include_router(system.router)
api_router.include_router(workflows.router)
api_router.include_router(executions.router)
api_router.include_router(knowledge.router)
