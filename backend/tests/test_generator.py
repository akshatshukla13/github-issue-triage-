import sys
import zipfile
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from app.services.generator_service import build_package, parse_repo_input


def test_parse_repo_input():
    assert parse_repo_input('https://github.com/kubernetes/kubernetes') == ('kubernetes', 'kubernetes')
    assert parse_repo_input('kubernetes/kubernetes') == ('kubernetes', 'kubernetes')
    assert parse_repo_input('https://github.com/a/b/issues/3') == ('a', 'b')


def _synthetic_issues():
    issues = []
    n = 0
    topics = {
        'bug': ['crash panic fails error broken exception startup dies',
                'pod crashes with panic and fails to start, error in logs'],
        'enhancement': ['add support feature request would like new option',
                        'feature request: please add support for configuring'],
    }
    for label, bodies in topics.items():
        for i in range(40):
            n += 1
            issues.append({'number': n, 'title': f'{label} report {i}: {bodies[i % 2][:40]}',
                           'body': bodies[i % 2] * 3, 'labels': label,
                           'state': 'open', 'created_at': '2026-01-01T00:00:00Z'})
    return issues


def test_build_package_classifier(tmp_path):
    metrics, zip_path = build_package(_synthetic_issues(), 'octo', 'demo',
                                      tmp_path, min_examples=10)
    assert metrics['mode'] == 'classifier'
    assert metrics['accuracy'] is not None and metrics['accuracy'] > 0.8
    assert {c['label'] for c in metrics['classes']} == {'bug', 'enhancement'}
    with zipfile.ZipFile(zip_path) as z:
        names = z.namelist()
    assert any(n.endswith('bot/triage_bot.py') for n in names)
    assert any(n.endswith('bot/model/triage_bundle.joblib') for n in names)
    assert any(n.endswith('.github/workflows/issue-triage-bot.yml') for n in names)
