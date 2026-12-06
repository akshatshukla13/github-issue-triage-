from fastapi import APIRouter
from app.api.v1.endpoints import (duplicates, generator, github, health,
                                  history, issues, models, queue, stats, triage)

api_router = APIRouter()
api_router.include_router(health.router)
api_router.include_router(triage.router)
api_router.include_router(duplicates.router)
api_router.include_router(models.router)
api_router.include_router(issues.router)
api_router.include_router(stats.router)
api_router.include_router(history.router)
api_router.include_router(github.router)
api_router.include_router(queue.router)
api_router.include_router(generator.router)
