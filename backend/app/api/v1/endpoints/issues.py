from fastapi import APIRouter, Query
from app.services.dataset_service import list_issues

router = APIRouter(prefix='/issues', tags=['issues'])

@router.get('')
def issues(search: str = '', kind: str = None, page: int = Query(1, ge=1),
           page_size: int = Query(20, ge=1, le=100)):
    return list_issues(search=search, kind=kind, page=page, page_size=page_size)
