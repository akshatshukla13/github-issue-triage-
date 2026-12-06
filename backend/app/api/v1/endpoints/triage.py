import csv
import io

from fastapi import APIRouter, File, UploadFile

from app.db.database import add_history
from app.ml.model_service import model_service
from app.schemas.triage import TriageRequest

router = APIRouter(prefix='/triage', tags=['triage'])

@router.post('')
def triage_issue(payload: TriageRequest):
    result = model_service.predict(payload.title, payload.body,
                                   threshold=payload.threshold, top_k=payload.top_k,
                                   model=payload.model)
    result['history_id'] = add_history(payload.title, payload.body,
                                       result['predicted_kind'], result['confidence'],
                                       result['duplicates'])
    return result

@router.post('/batch')
async def triage_batch(file: UploadFile = File(...)):
    # CSV with title,body columns -> one prediction per row.
    raw = (await file.read()).decode('utf-8', errors='ignore')
    reader = csv.DictReader(io.StringIO(raw))
    results = []
    for row in reader:
        title = (row.get('title') or '').strip()
        if not title:
            continue
        r = model_service.predict(title, row.get('body') or '')
        results.append({'title': title, 'predicted_kind': r['predicted_kind'],
                        'confidence': r['confidence'],
                        'duplicate_count': len(r['duplicates'])})
        add_history(title, row.get('body') or '', r['predicted_kind'],
                    r['confidence'], r['duplicates'])
    return {'rows': len(results), 'results': results}
