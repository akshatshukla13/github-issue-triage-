from fastapi import APIRouter, Query
from app.ml.benchmarks import CLASS_REPORT, CONFUSION_LABELS, CONFUSION_MATRIX, MODEL_METRICS, SELECTION_RULES

router = APIRouter(prefix='/models', tags=['models'])

@router.get('')
def models():
    return {'metrics': MODEL_METRICS, 'selected_by_accuracy': SELECTION_RULES['accuracy'],
            'note': 'Benchmarks from the original notebook run on the full 9,862-issue dataset.'}

@router.get('/select')
def select_model(priority: str = Query('accuracy', pattern='^(accuracy|speed|balanced)$')):
    # Notebook section 6: accuracy -> best CV F1, speed -> fastest within
    # 0.03 F1 of best, balanced -> best F1 per second.
    return {'priority': priority, 'selected_model': SELECTION_RULES[priority]}

@router.get('/confusion-matrix')
def confusion_matrix():
    return {'labels': CONFUSION_LABELS, 'matrix': CONFUSION_MATRIX, 'class_report': CLASS_REPORT}
