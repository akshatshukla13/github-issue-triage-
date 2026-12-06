import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from fastapi.testclient import TestClient
from app.main import app

def test_health_and_triage():
    with TestClient(app) as client:  # lifespan trains/loads the model
        assert client.get('/api/v1/health').json()['status'] == 'ok'
        r = client.post('/api/v1/triage', json={
            'title': 'kubelet panic on arm64: kubeadm init failed',
            'body': 'Running kubeadm init on an arm64 machine with Kubernetes fails.'})
        assert r.status_code == 200
        body = r.json()
        assert body['predicted_kind'] in ['bug', 'feature', 'documentation', 'regression',
                                          'failing-test', 'cleanup', 'support', 'flake']
        assert 0.0 <= body['confidence'] <= 1.0
