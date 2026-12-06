import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

import pytest
from fastapi.testclient import TestClient

from app.main import app
from app.services.github_service import GitHubError, parse_issue_url


def test_parse_issue_url():
    assert parse_issue_url('https://github.com/kubernetes/kubernetes/issues/113766') == \
        ('kubernetes', 'kubernetes', 113766)
    with pytest.raises(GitHubError):
        parse_issue_url('https://example.com/not/an/issue')


def test_webhook_queues_opened_issue():
    payload = {
        'action': 'opened',
        'repository': {'full_name': 'octo/demo'},
        'issue': {'number': 42, 'title': 'Pod crashes on startup with panic',
                  'body': 'The container keeps crashing and restarting after deploy.',
                  'labels': [], 'state': 'open',
                  'html_url': 'https://github.com/octo/demo/issues/42',
                  'created_at': '2026-10-01T00:00:00Z'},
    }
    with TestClient(app) as client:
        r = client.post('/api/v1/github/webhook', json=payload)
        assert r.status_code == 200 and r.json()['handled'] is True
        q = client.get('/api/v1/queue', params={'status': 'pending'}).json()
        item = [i for i in q['items'] if i['number'] == 42 and i['repo'] == 'octo/demo'][0]
        # maintainer corrects the prediction -> saved as training data
        d = client.post(f"/api/v1/queue/{item['id']}/decision",
                        json={'action': 'correct', 'corrected_kind': 'bug'})
        assert d.json()['status'] == 'corrected'
        csv_text = client.get('/api/v1/queue/export-corrections').text
        assert 'kind/bug' in csv_text and 'Pod crashes' in csv_text
