# Verified results from the original notebook run on the FULL dataset
# (9,862 kubernetes/kubernetes issues, 8,392 labelled, TF-IDF 3000 features,
# bigram, stratified 80/20 split, random_state=42). These are the numbers
# shown on the Models page; live training on the bundled sample will differ.

MODEL_METRICS = [
    {'model': 'Naive Bayes',        'accuracy': 0.8386, 'f1': 0.8019, 'train_s': 0.0,  'cv_f1_mean': 0.8021, 'cv_f1_std': 0.0042, 'cv_time_s': 0.3},
    {'model': 'SVM (Linear)',       'accuracy': 0.8731, 'f1': 0.8569, 'train_s': 2.1,  'cv_f1_mean': 0.8505, 'cv_f1_std': 0.0033, 'cv_time_s': 1.9},
    {'model': 'Random Forest',      'accuracy': 0.8928, 'f1': 0.8768, 'train_s': 11.8, 'cv_f1_mean': 0.8731, 'cv_f1_std': 0.0044, 'cv_time_s': 42.7},
    {'model': 'Logistic Regression','accuracy': 0.8690, 'f1': 0.8413, 'train_s': 1.2,  'cv_f1_mean': 0.8381, 'cv_f1_std': 0.0045, 'cv_time_s': 2.3},
]

# select_model(priority) from the notebook, section 6
SELECTION_RULES = {
    'accuracy': 'Random Forest',  # highest mean CV F1
    'speed': 'SVM (Linear)',      # fastest model within 0.03 F1 of the best
    'balanced': 'Naive Bayes',    # best F1 per second of CV time
}

# Random Forest on the held-out test set (rows = actual, cols = predicted)
CONFUSION_LABELS = ['bug', 'cleanup', 'documentation', 'failing-test', 'feature', 'flake', 'regression', 'support']
CONFUSION_MATRIX = [
    [825, 3, 0, 1, 9, 1, 0, 6],
    [5, 20, 0, 1, 10, 0, 0, 0],
    [11, 0, 0, 0, 4, 0, 0, 3],
    [2, 0, 0, 192, 0, 1, 0, 0],
    [38, 1, 0, 0, 304, 0, 0, 4],
    [3, 0, 0, 4, 0, 135, 0, 1],
    [1, 0, 0, 1, 0, 0, 0, 0],
    [57, 0, 0, 1, 12, 0, 0, 23],
]

CLASS_REPORT = [
    {'kind': 'bug',           'precision': 0.88, 'recall': 0.98, 'f1': 0.92, 'support': 845},
    {'kind': 'cleanup',       'precision': 0.83, 'recall': 0.56, 'f1': 0.67, 'support': 36},
    {'kind': 'documentation', 'precision': 0.00, 'recall': 0.00, 'f1': 0.00, 'support': 18},
    {'kind': 'failing-test',  'precision': 0.96, 'recall': 0.98, 'f1': 0.97, 'support': 195},
    {'kind': 'feature',       'precision': 0.90, 'recall': 0.88, 'f1': 0.89, 'support': 347},
    {'kind': 'flake',         'precision': 0.99, 'recall': 0.94, 'f1': 0.96, 'support': 143},
    {'kind': 'regression',    'precision': 0.00, 'recall': 0.00, 'f1': 0.00, 'support': 2},
    {'kind': 'support',       'precision': 0.62, 'recall': 0.25, 'f1': 0.35, 'support': 93},
]

# Full-dataset label distribution (notebook section 2)
FULL_DATASET = {
    'total_issues': 9862, 'cleaned_issues': 9829, 'labelled_issues': 8392,
    'labelled_share_pct': 85.1, 'tfidf_features': 3000,
    'duplicate_pairs_at_0_65': 6652,
    'label_distribution': {'bug': 4224, 'feature': 1734, 'failing-test': 972,
                           'flake': 717, 'support': 467, 'cleanup': 181,
                           'documentation': 90, 'regression': 12},
}
