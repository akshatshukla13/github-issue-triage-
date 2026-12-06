# The review queue: predictions a maintainer acts on.
# confirm  -> prediction was right
# correct  -> prediction was wrong; the right kind is saved and can be
#             exported as extra training data (GET /queue/export-corrections)
# dismiss  -> not worth triaging (spam, PR-in-disguise, ...)
import csv
import io
from typing import Optional

from fastapi import APIRouter, HTTPException
from fastapi.responses import PlainTextResponse
from pydantic import BaseModel

from app.db.database import (corrected_items, decide_queue_item, list_queue,
                             queue_counts)
from app.ml.preprocessing import KINDS

router = APIRouter(prefix='/queue', tags=['queue'])


class DecisionIn(BaseModel):
    action: str  # confirm | correct | dismiss
    corrected_kind: Optional[str] = None


@router.get('')
def queue(status: Optional[str] = None, limit: int = 200):
    return {'counts': queue_counts(), 'items': list_queue(status=status, limit=limit)}


@router.get('/counts')
def counts():
    return queue_counts()


@router.post('/{item_id}/decision')
def decision(item_id: int, payload: DecisionIn):
    if payload.action == 'confirm':
        ok = decide_queue_item(item_id, 'confirmed')
    elif payload.action == 'dismiss':
        ok = decide_queue_item(item_id, 'dismissed')
    elif payload.action == 'correct':
        if payload.corrected_kind not in KINDS:
            raise HTTPException(422, f'corrected_kind must be one of {KINDS}')
        ok = decide_queue_item(item_id, 'corrected', corrected_kind=payload.corrected_kind)
    else:
        raise HTTPException(422, "action must be 'confirm', 'correct' or 'dismiss'")
    if not ok:
        raise HTTPException(404, f'Queue item {item_id} not found')
    return {'id': item_id, 'status': {'confirm': 'confirmed', 'correct': 'corrected',
                                      'dismiss': 'dismissed'}[payload.action],
            'corrected_kind': payload.corrected_kind}


@router.get('/export-corrections')
def export_corrections():
    # Corrections as dataset-shaped CSV: append these rows to a training
    # CSV (labels carry the corrected kind/*) and retrain to teach the model.
    buf = io.StringIO()
    writer = csv.writer(buf)
    writer.writerow(['title', 'body', 'labels'])
    for it in corrected_items():
        writer.writerow([it['title'], it['body'], f"kind/{it['corrected_kind']}"])
    return PlainTextResponse(buf.getvalue(), media_type='text/csv',
                             headers={'Content-Disposition':
                                      'attachment; filename=corrections.csv'})
