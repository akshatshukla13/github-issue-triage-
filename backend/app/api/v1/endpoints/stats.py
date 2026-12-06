from fastapi import APIRouter
from app.services.dataset_service import get_stats

router = APIRouter(prefix='/stats', tags=['stats'])

@router.get('')
def stats():
    return get_stats()
