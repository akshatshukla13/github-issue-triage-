# Trains / loads the triage models and answers predictions + duplicates.
# Pipeline = notebook: clean_text -> TF-IDF(3000, 1-2 grams) -> classifiers.
# Default serving model is Random Forest (the one select_model('accuracy')
# chose), but all 4 notebook classifiers are trained so the UI can compare
# them live on the same input. Duplicates = cosine similarity of TF-IDF
# vectors, threshold 0.65 by default (notebook section 8).
import threading

import joblib
import numpy as np
import pandas as pd
from sklearn.ensemble import RandomForestClassifier
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.linear_model import LogisticRegression
from sklearn.metrics.pairwise import cosine_similarity
from sklearn.naive_bayes import MultinomialNB
from sklearn.svm import LinearSVC

from app.core.config import settings
from app.ml.preprocessing import clean_text, get_kind

_lock = threading.Lock()

DEFAULT_MODEL = 'Random Forest'
CLASSIFIER_FACTORIES = {
    'Naive Bayes': lambda: MultinomialNB(),
    'SVM (Linear)': lambda: LinearSVC(max_iter=2000),
    'Random Forest': lambda: RandomForestClassifier(n_estimators=100, random_state=42, n_jobs=-1),
    'Logistic Regression': lambda: LogisticRegression(max_iter=1000),
}

class TriageModel:
    def __init__(self):
        self.vectorizer = None
        self.classifier = None   # default model (Random Forest)
        self.classifiers = {}    # all 4 notebook models, for live comparison
        self.df = None          # loaded issues (cleaned)
        self.matrix = None      # TF-IDF matrix for the loaded issues
        self.dataset_name = ''
        self.trained_on = 0

    # ------------------------------------------------------------- loading
    def load_dataset(self):
        path = settings.DATASET_PATH
        df = pd.read_csv(path, on_bad_lines='skip')
        df = df.dropna(subset=['title']).copy()
        df['body'] = df['body'].fillna('')
        df['labels'] = df['labels'].fillna('')
        if 'kind' not in df.columns:
            df['kind'] = df['labels'].apply(get_kind)
        df = df.drop_duplicates(subset=['id']).reset_index(drop=True)
        df['clean_text'] = (df['title'].fillna('') + ' ' + df['body']).apply(clean_text)
        df = df[df['clean_text'].str.split().str.len() >= 3].reset_index(drop=True)
        self.df = df
        self.dataset_name = path.name
        return df

    def train(self):
        df = self.load_dataset()
        self.vectorizer = TfidfVectorizer(max_features=3000, min_df=2,
                                          max_df=0.9, ngram_range=(1, 2))
        self.matrix = self.vectorizer.fit_transform(df['clean_text'])
        labelled = df[df['kind'].notna()]
        X = self.vectorizer.transform(labelled['clean_text'])
        self.classifiers = {}
        for name, make in CLASSIFIER_FACTORIES.items():
            clf = make()
            clf.fit(X, labelled['kind'])
            self.classifiers[name] = clf
        self.classifier = self.classifiers[DEFAULT_MODEL]
        self.trained_on = int(labelled.shape[0])
        return self

    def save(self):
        settings.MODEL_PATH.parent.mkdir(parents=True, exist_ok=True)
        joblib.dump({'vectorizer': self.vectorizer, 'classifier': self.classifier,
                     'classifiers': self.classifiers,
                     'dataset_name': self.dataset_name, 'trained_on': self.trained_on},
                    settings.MODEL_PATH)

    def load_or_train(self):
        with _lock:
            if settings.MODEL_PATH.exists():
                try:
                    bundle = joblib.load(settings.MODEL_PATH)
                    self.vectorizer = bundle['vectorizer']
                    self.classifier = bundle['classifier']
                    # older bundles saved only the default model
                    self.classifiers = bundle.get('classifiers') or {DEFAULT_MODEL: self.classifier}
                    self.dataset_name = bundle.get('dataset_name', '')
                    self.trained_on = bundle.get('trained_on', 0)
                    self.load_dataset()
                    self.matrix = self.vectorizer.transform(self.df['clean_text'])
                    return self
                except Exception:
                    pass  # stale/corrupt model file -> retrain below
            self.train()
            self.save()
            return self

    @property
    def ready(self):
        return self.classifier is not None and self.vectorizer is not None

    # ---------------------------------------------------------- prediction
    def predict(self, title, body, threshold=None, top_k=5, model=None, exclude_number=None):
        threshold = settings.DUPLICATE_THRESHOLD if threshold is None else threshold
        model_used = model if model in self.classifiers else DEFAULT_MODEL
        if model_used not in self.classifiers:
            model_used = next(iter(self.classifiers), DEFAULT_MODEL)
        clf = self.classifiers.get(model_used, self.classifier)
        vec = self.vectorizer.transform([clean_text(f'{title} {body or ""}')])
        kind = str(clf.predict(vec)[0])
        probabilities = {}
        if hasattr(clf, 'predict_proba'):
            proba = clf.predict_proba(vec)[0]
            probabilities = {str(c): round(float(p), 4)
                             for c, p in zip(clf.classes_, proba)}
        elif hasattr(clf, 'decision_function'):
            # LinearSVC has no probabilities: softmax over decision scores
            scores = clf.decision_function(vec)[0]
            exp = np.exp(scores - scores.max())
            proba = exp / exp.sum()
            probabilities = {str(c): round(float(p), 4)
                             for c, p in zip(clf.classes_, proba)}
        sims = cosine_similarity(vec, self.matrix).flatten()
        if exclude_number is not None and 'number' in self.df.columns:
            # an issue synced from GitHub is in the corpus: don't flag itself
            sims = sims.copy()
            sims[(self.df['number'] == exclude_number).to_numpy()] = 0.0
        order = np.argsort(sims)[::-1][:top_k]
        duplicates = [{'number': int(self.df.loc[i, 'number']) if 'number' in self.df.columns else None,
                       'title': str(self.df.loc[i, 'title']),
                       'kind': None if pd.isna(self.df.loc[i, 'kind']) else str(self.df.loc[i, 'kind']),
                       'score': round(float(sims[i]), 3)}
                      for i in order if sims[i] >= threshold]
        similar = [{'number': int(self.df.loc[i, 'number']) if 'number' in self.df.columns else None,
                    'title': str(self.df.loc[i, 'title']),
                    'score': round(float(sims[i]), 3)} for i in order]
        # words that pushed the prediction: highest TF-IDF terms in this issue
        feature_names = np.array(self.vectorizer.get_feature_names_out())
        arr = vec.toarray()[0]
        top_terms = [str(feature_names[i]) for i in np.argsort(arr)[::-1][:8] if arr[i] > 0]
        return {'predicted_kind': kind,
                'model_used': model_used,
                'available_models': sorted(self.classifiers.keys()),
                'confidence': probabilities.get(kind, 0.0),
                'probabilities': dict(sorted(probabilities.items(), key=lambda kv: -kv[1])),
                'top_terms': top_terms,
                'duplicates': duplicates,
                'similar': similar,
                'threshold': threshold}

    # ------------------------------------------------------------ dataset
    def duplicate_pairs(self, threshold=0.65, limit=50):
        # Chunked all-pairs: a dense 9,829 x 9,829 similarity matrix would
        # need ~770 MB RAM. Row blocks of 512 keep it small, take ~3 s on
        # the full dataset, and still count every pair >= threshold.
        from scipy import sparse
        X = self.matrix
        n = X.shape[0]
        found = []
        for s in range(0, n, 512):
            e = min(s + 512, n)
            sim = cosine_similarity(X[s:e], X)
            for li in range(e - s):
                gi = s + li
                row = sim[li, gi + 1:]
                for j in np.where(row >= threshold)[0]:
                    found.append((float(row[j]), gi, gi + 1 + int(j)))
        found.sort(reverse=True)
        pairs = [{'score': round(score, 3),
                  'issue_a': {'number': int(self.df.loc[i, 'number']), 'title': str(self.df.loc[i, 'title'])},
                  'issue_b': {'number': int(self.df.loc[j, 'number']), 'title': str(self.df.loc[j, 'title'])}}
                 for score, i, j in found[:limit]]
        return {'threshold': threshold, 'total_pairs': len(found), 'pairs': pairs}

    def append_corpus(self, rows):
        # Add freshly synced GitHub issues to the duplicate-search corpus
        # (vectorizer transform only, no retraining). Dedupes on title.
        from scipy import sparse
        existing = set(self.df['title'].astype(str)) if self.df is not None else set()
        new = [r for r in rows if str(r.get('title', '')) not in existing]
        if not new:
            return 0
        import pandas as pd
        add = pd.DataFrame(new)
        for col in ['id', 'number', 'title', 'body', 'labels', 'state', 'created_at', 'kind', 'clean_text']:
            if col not in add.columns:
                add[col] = None
        add['body'] = add['body'].fillna('')
        add['labels'] = add['labels'].fillna('')
        add['clean_text'] = (add['title'].fillna('') + ' ' + add['body']).apply(clean_text)
        add = add[add['clean_text'].str.split().str.len() >= 3]
        if add.empty:
            return 0
        for col in self.df.columns:
            if col not in add.columns:
                add[col] = None
        add = add[self.df.columns]
        vecs = self.vectorizer.transform(add['clean_text'])
        self.df = pd.concat([self.df, add], ignore_index=True)
        self.matrix = sparse.vstack([self.matrix, vecs]).tocsr()
        return int(add.shape[0])

model_service = TriageModel()
