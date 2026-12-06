# Full training run, mirroring the notebook end to end:
#   python -m scripts.train_model --dataset data/kubernetes_issues.csv
# Trains all 4 classifiers, prints the comparison table + 5-fold CV,
# then saves the accuracy-winner (Random Forest) + vectorizer for the API.
# Put the full kubernetes_issues.csv in backend/data/ first (see README).
import argparse
import json
import sys
import time
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

import joblib
import pandas as pd
from sklearn.ensemble import RandomForestClassifier
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.linear_model import LogisticRegression
from sklearn.metrics import accuracy_score, precision_recall_fscore_support
from sklearn.model_selection import StratifiedKFold, cross_validate, train_test_split
from sklearn.naive_bayes import MultinomialNB
from sklearn.svm import LinearSVC

from app.ml.preprocessing import clean_text, get_kind

CLASSIFIERS = {
    'Naive Bayes': MultinomialNB(),
    'SVM (Linear)': LinearSVC(max_iter=2000),
    'Random Forest': RandomForestClassifier(n_estimators=100, random_state=42),
    'Logistic Regression': LogisticRegression(max_iter=1000),
}

def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--dataset', default='data/sample_issues.csv')
    ap.add_argument('--cv', action='store_true', help='also run 5-fold CV (slow for Random Forest)')
    args = ap.parse_args()

    base = Path(__file__).resolve().parents[1]
    df = pd.read_csv(base / args.dataset, on_bad_lines='skip')
    df = df.dropna(subset=['title']).copy()
    df['body'] = df['body'].fillna(''); df['labels'] = df['labels'].fillna('')
    if 'kind' not in df.columns:
        df['kind'] = df['labels'].apply(get_kind)
    df = df.drop_duplicates(subset=['id']).reset_index(drop=True)
    df['clean_text'] = (df['title'] + ' ' + df['body']).apply(clean_text)
    df = df[df['clean_text'].str.split().str.len() >= 3].reset_index(drop=True)
    print(f'issues: {df.shape[0]}  labelled: {df["kind"].notna().sum()}')

    tfidf = TfidfVectorizer(max_features=3000, min_df=2, max_df=0.9, ngram_range=(1, 2))
    X_all = tfidf.fit_transform(df['clean_text'])
    kdf = df[df['kind'].notna()]
    Xk, yk = X_all[kdf.index], kdf['kind']
    X_tr, X_te, y_tr, y_te = train_test_split(Xk, yk, test_size=0.2, random_state=42, stratify=yk)

    rows = []
    for name, clf in CLASSIFIERS.items():
        t0 = time.time(); clf.fit(X_tr, y_tr); train_s = time.time() - t0
        yp = clf.predict(X_te)
        _, _, f1, _ = precision_recall_fscore_support(y_te, yp, average='weighted', zero_division=0)
        rows.append({'model': name, 'accuracy': round(accuracy_score(y_te, yp), 4),
                     'f1': round(float(f1), 4), 'train_s': round(train_s, 1)})
        print(rows[-1])
        if args.cv:
            cv = StratifiedKFold(5, shuffle=True, random_state=42)
            s = cross_validate(clf, Xk, yk, cv=cv, scoring='f1_weighted', n_jobs=-1)
            print('  cv_f1:', round(s['test_score'].mean(), 4), '+-', round(s['test_score'].std(), 4))

    out = base / 'models'; out.mkdir(exist_ok=True)
    # refit every classifier on all labelled data for serving; the served
    # default is the accuracy winner (Random Forest)
    for clf in CLASSIFIERS.values():
        clf.fit(Xk, yk)
    best = CLASSIFIERS['Random Forest']
    joblib.dump({'vectorizer': tfidf, 'classifier': best,
                 'classifiers': CLASSIFIERS,
                 'dataset_name': Path(args.dataset).name, 'trained_on': int(len(kdf))},
                out / 'triage_model.joblib')
    (out / 'training_metrics.json').write_text(json.dumps(rows, indent=2))
    print('saved models/triage_model.joblib + models/training_metrics.json')

if __name__ == '__main__':
    main()
