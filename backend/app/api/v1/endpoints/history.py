from fastapi import APIRouter, Query
from app.db.database import clear_history, list_history

router = APIRouter(prefix='/history', tags=['history'])

@router.get('')
def history(limit: int = Query(100, ge=1, le=500)):
    return {'items': list_history(limit=limit)}

@router.delete('')
def delete_history():
    clear_history()
    return {'cleared': True}
