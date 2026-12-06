# Read-side helpers over the loaded dataset (explorer, stats, dup pairs).
import pandas as pd

from app.ml.benchmarks import FULL_DATASET
from app.ml.model_service import model_service

def get_stats():
    df = model_service.df
    dist = df['kind'].value_counts().to_dict() if df is not None else {}
    dist = {str(k): int(v) for k, v in dist.items() if pd.notna(k)}
    return {
        'loaded_dataset': model_service.dataset_name,
        'loaded_issues': int(df.shape[0]) if df is not None else 0,
        'trained_on_labelled': model_service.trained_on,
        'loaded_label_distribution': dist,
        'full_dataset_notebook': FULL_DATASET,
        'model_ready': model_service.ready,
    }

def list_issues(search='', kind=None, page=1, page_size=20):
    df = model_service.df
    view = df
    if kind:
        view = view[view['kind'] == kind]
    if search:
        mask = view['title'].str.contains(search, case=False, na=False) |                view['body'].str.contains(search, case=False, na=False)
        view = view[mask]
    total = int(view.shape[0])
    start = (page - 1) * page_size
    items = []
    for _, r in view.iloc[start:start + page_size].iterrows():
        items.append({'number': None if 'number' not in view.columns else int(r['number']),
                      'title': str(r['title']), 'body': str(r['body'])[:500],
                      'kind': None if pd.isna(r['kind']) else str(r['kind']),
                      'state': None if 'state' not in view.columns or pd.isna(r['state']) else str(r['state']),
                      'created_at': None if 'created_at' not in view.columns or pd.isna(r['created_at']) else str(r['created_at'])})
    return {'total': total, 'page': page, 'page_size': page_size, 'items': items}
