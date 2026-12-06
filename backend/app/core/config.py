# Central settings. Every value can be overridden with an environment variable.
import os
from pathlib import Path

BASE_DIR = Path(__file__).resolve().parents[2]  # backend/

class Settings:
    APP_NAME: str = os.getenv('APP_NAME', 'GitHub Issue Triage API')
    APP_VERSION: str = '1.0.0'
    API_PREFIX: str = '/api/v1'
    # Dataset used to train/serve. Default is the FULL kubernetes dataset
    # (9,862 issues, gzipped). Use DATASET_PATH=data/sample_issues.csv for a
    # fast dev start on the 1,252-issue sample instead.
    DATASET_PATH: Path = BASE_DIR / os.getenv('DATASET_PATH', 'data/kubernetes_issues.csv.gz')
    MODEL_PATH: Path = BASE_DIR / os.getenv('MODEL_PATH', 'models/triage_model.joblib')
    DB_PATH: Path = BASE_DIR / 'data' / 'triage_history.db'
    DUPLICATE_THRESHOLD: float = float(os.getenv('DUPLICATE_THRESHOLD', '0.65'))
    CORS_ORIGINS: list = os.getenv(
        'CORS_ORIGINS', 'http://localhost:5173,http://127.0.0.1:5173'
    ).split(',')
    # GitHub integration. Public repos work with no token (60 req/hr);
    # a token raises limits and is REQUIRED to apply labels back to GitHub.
    GITHUB_TOKEN: str = os.getenv('GITHUB_TOKEN', '')
    GITHUB_WEBHOOK_SECRET: str = os.getenv('GITHUB_WEBHOOK_SECRET', '')

settings = Settings()
