# GitHub workflows that make this a tool, not a demo:
#   fetch one real issue -> triage it -> it lands in the review queue
#   sync a repo's recent issues -> stored locally + added to the
#     duplicate-search corpus + (optionally) all triaged into the queue
#   apply the predicted kind/* label back to GitHub (needs GITHUB_TOKEN)
#   webhook: a repo can POST new-issue events here and they auto-triage
import hashlib
import hmac
from typing import List, Optional

from fastapi import APIRouter, HTTPException, Request
from pydantic import BaseModel, Field

from app.core.config import settings
from app.db.database import (add_history, add_queue_item, list_synced,
                             synced_repos, upsert_synced_issue)
from app.ml.model_service import model_service
from app.services import github_service as gh

router = APIRouter(prefix='/github', tags=['github'])


class FetchIssueIn(BaseModel):
    url: Optional[str] = None
    owner: Optional[str] = None
    repo: Optional[str] = None
    number: Optional[int] = None
    model: Optional[str] = None


class SyncIn(BaseModel):
    owner: str = Field(..., examples=['kubernetes'])
    repo: str = Field(..., examples=['kubernetes'])
    max_issues: int = Field(default=100, ge=1, le=500)
    state: str = Field(default='all', pattern='^(open|closed|all)$')
    triage: bool = True


class ApplyLabelsIn(BaseModel):
    owner: str
    repo: str
    number: int
    labels: List[str]


def _triage_and_queue(issue, model=None):
    result = model_service.predict(issue['title'], issue['body'], model=model,
                                   exclude_number=issue['number'])
    qid = add_queue_item(issue['repo'], issue['number'], issue['title'],
                         issue['body'], result)
    add_history(issue['title'], issue['body'], result['predicted_kind'],
                result['confidence'], result['duplicates'])
    return {**result, 'queue_id': qid}


@router.get('/status')
def status():
    return {'token_configured': gh.token_configured(),
            'rate_note': 'With a token: 5,000 req/hr. Without: 60 req/hr (public repos only).',
            'synced_repos': synced_repos(),
            'webhook_url': '/api/v1/github/webhook',
            'webhook_secret_configured': bool(settings.GITHUB_WEBHOOK_SECRET)}


@router.post('/fetch-issue')
def fetch_issue(payload: FetchIssueIn):
    try:
        if payload.url:
            owner, repo, number = gh.parse_issue_url(payload.url)
        elif payload.owner and payload.repo and payload.number:
            owner, repo, number = payload.owner, payload.repo, payload.number
        else:
            raise HTTPException(422, 'Give either url or owner + repo + number.')
        issue = gh.fetch_issue(owner, repo, number)
    except gh.GitHubError as e:
        raise HTTPException(400, str(e))
    upsert_synced_issue(issue, source='fetch')
    model_service.append_corpus([issue])
    return {'issue': issue, 'triage': _triage_and_queue(issue, payload.model)}


@router.post('/sync')
def sync_repo(payload: SyncIn):
    try:
        issues = gh.fetch_issues(payload.owner, payload.repo,
                                 max_issues=payload.max_issues, state=payload.state)
    except gh.GitHubError as e:
        raise HTTPException(400, str(e))
    for issue in issues:
        upsert_synced_issue(issue, source='sync')
    added = model_service.append_corpus(issues)
    queued = 0
    if payload.triage:
        for issue in issues:
            _triage_and_queue(issue)
            queued += 1
    return {'repo': f'{payload.owner}/{payload.repo}', 'fetched': len(issues),
            'added_to_corpus': added, 'queued_for_review': queued}


@router.get('/synced')
def synced(repo: Optional[str] = None, limit: int = 200):
    return {'items': list_synced(repo=repo, limit=limit)}


@router.post('/apply-labels')
def apply_labels(payload: ApplyLabelsIn):
    try:
        applied = gh.apply_labels(payload.owner, payload.repo, payload.number, payload.labels)
    except gh.TokenMissing as e:
        raise HTTPException(400, str(e))
    except gh.GitHubError as e:
        raise HTTPException(502, str(e))
    return {'applied_labels': applied}


@router.post('/webhook')
async def webhook(request: Request):
    raw = await request.body()
    if settings.GITHUB_WEBHOOK_SECRET:
        sig = request.headers.get('X-Hub-Signature-256', '')
        expected = 'sha256=' + hmac.new(settings.GITHUB_WEBHOOK_SECRET.encode(),
                                        raw, hashlib.sha256).hexdigest()
        if not hmac.compare_digest(sig, expected):
            raise HTTPException(401, 'Bad webhook signature.')
    payload = await request.json()
    if payload.get('action') != 'opened' or 'issue' not in payload:
        return {'handled': False, 'reason': 'only action=opened with an issue is triaged'}
    repo_full = payload['repository']['full_name']
    owner, repo = repo_full.split('/', 1)
    issue = gh._to_issue(owner, repo, payload['issue'])
    upsert_synced_issue(issue, source='webhook')
    model_service.append_corpus([issue])
    triage = _triage_and_queue(issue)
    return {'handled': True, 'queue_id': triage['queue_id'],
            'predicted_kind': triage['predicted_kind']}
