from fastapi import APIRouter, Query
from app.ml.model_service import model_service

router = APIRouter(prefix='/duplicates', tags=['duplicates'])

@router.get('/pairs')
def duplicate_pairs(threshold: float = Query(0.65, ge=0.0, le=1.0), limit: int = Query(50, ge=1, le=200)):
    return model_service.duplicate_pairs(threshold=threshold, limit=limit)
