from fastapi import APIRouter
from app.core.config import settings
from app.ml.model_service import model_service

router = APIRouter(tags=['health'])

@router.get('/health')
def health():
    return {'status': 'ok', 'app': settings.APP_NAME, 'version': settings.APP_VERSION,
            'model_ready': model_service.ready, 'dataset': model_service.dataset_name}
