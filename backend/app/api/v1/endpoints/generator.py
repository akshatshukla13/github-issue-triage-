# Bot Generator endpoints: paste a repo link, get a ready-to-add bot.
from typing import Optional

from fastapi import APIRouter, HTTPException
from fastapi.responses import FileResponse
from pydantic import BaseModel, Field

from app.services import generator_service as gen

router = APIRouter(prefix='/generator', tags=['generator'])


class GenerateIn(BaseModel):
    repo: str = Field(..., examples=['https://github.com/kubernetes/kubernetes'])
    max_issues: int = Field(default=2000, ge=100, le=5000)
    label_prefix: Optional[str] = Field(
        default=None, examples=['kind/'],
        description='Only learn labels with this prefix, e.g. kind/ on Kubernetes. '
                    'Empty = learn the repo\'s most-used type labels.')
    min_label_examples: int = Field(default=15, ge=5, le=100)


@router.post('/jobs', status_code=202)
def create(payload: GenerateIn):
    try:
        job = gen.create_job(payload.repo, max_issues=payload.max_issues,
                             label_prefix=payload.label_prefix or None,
                             min_examples=payload.min_label_examples)
    except ValueError as e:
        raise HTTPException(422, str(e))
    return job


@router.get('/jobs/{job_id}')
def status(job_id: str):
    job = gen.get_job(job_id)
    if not job:
        raise HTTPException(404, 'Job not found (jobs live in memory; a '
                                 'backend restart clears them).')
    return job


@router.get('/jobs/{job_id}/download')
def download(job_id: str):
    path = gen.job_zip_path(job_id)
    if not path:
        raise HTTPException(404, 'Package not ready yet.')
    return FileResponse(path, media_type='application/zip', filename=path.name)
