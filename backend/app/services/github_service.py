# Thin wrapper over the GitHub REST API (https://api.github.com).
# - Public repos: no token needed (60 requests/hour, enough for real use
#   on a maintainer's own triage sessions).
# - GITHUB_TOKEN in the environment: higher limits, and REQUIRED for
#   apply_labels (writing back to GitHub).
# Transport is stdlib urllib on purpose: it honours the standard
# http_proxy/https_proxy environment on machines that need an egress
# proxy, with no extra dependency - one less thing to break in production.
# Everything returns plain dicts in the shape the rest of the app uses.
import json
import re
import urllib.error
import urllib.parse
import urllib.request

from app.core.config import settings
from app.ml.preprocessing import get_kind

API = 'https://api.github.com'
_URL_RE = re.compile(r'github\.com/([^/]+)/([^/]+)/issues/(\d+)')


class GitHubError(Exception):
    def __init__(self, message, status=None):
        super().__init__(message)
        self.status = status


class TokenMissing(GitHubError):
    pass


def parse_issue_url(url):
    # 'https://github.com/kubernetes/kubernetes/issues/113766'
    # -> ('kubernetes', 'kubernetes', 113766)
    m = _URL_RE.search(url or '')
    if not m:
        raise GitHubError('Not a GitHub issue URL. Expected '
                          'https://github.com/<owner>/<repo>/issues/<number>')
    return m.group(1), m.group(2), int(m.group(3))


def token_configured():
    return bool(settings.GITHUB_TOKEN)


def _headers():
    h = {'Accept': 'application/vnd.github+json',
         'User-Agent': 'github-issue-triage',
         'X-GitHub-Api-Version': '2022-11-28'}
    if settings.GITHUB_TOKEN:
        h['Authorization'] = f'Bearer {settings.GITHUB_TOKEN}'
    return h


def _request(method, path, params=None, payload=None):
    url = API + path
    if params:
        url += '?' + urllib.parse.urlencode(params)
    return _request_url(method, url, payload=payload)


def _request_url(method, url, payload=None):
    # returns (status, headers, parsed_json). Follows GitHub's cursor
    # pagination: large repos reject ?page=11+ with 422, so list calls
    # must follow the Link header's rel="next" URL instead.
    data = json.dumps(payload).encode() if payload is not None else None
    headers = _headers()
    if data is not None:
        headers['Content-Type'] = 'application/json'
    req = urllib.request.Request(url, data=data, headers=headers, method=method)
    try:
        with urllib.request.urlopen(req, timeout=30) as r:
            return r.status, r.headers, json.loads(r.read().decode('utf-8') or 'null')
    except urllib.error.HTTPError as e:
        body = e.read().decode('utf-8', errors='ignore')
        try:
            parsed = json.loads(body or 'null')
        except json.JSONDecodeError:
            parsed = None
        return e.code, e.headers, parsed if parsed is not None else {'raw': body[:300]}
    except urllib.error.URLError as e:
        raise GitHubError(f'Could not reach api.github.com: {e.reason}')


def _next_link(headers):
    link = headers.get('Link') if headers else None
    if not link:
        return None
    for part in link.split(','):
        if 'rel="next"' in part:
            m = re.search(r'<([^>]+)>', part)
            if m:
                return m.group(1)
    return None


def _check(status, what):
    if status == 404:
        raise GitHubError(f'{what} not found.', status=404)
    if status in (401, 403):
        raise GitHubError('GitHub API rate limit, forbidden, or bad token. '
                          'Set a valid GITHUB_TOKEN in the backend environment '
                          'and retry.', status=status)


def _to_issue(owner, repo, raw):
    labels = [l['name'] for l in raw.get('labels', [])]
    return {'repo': f'{owner}/{repo}',
            'number': raw['number'],
            'title': raw['title'],
            'body': raw.get('body') or '',
            'labels': ', '.join(labels),
            'actual_kind': get_kind(', '.join(labels)),
            'state': raw.get('state'),
            'html_url': raw.get('html_url'),
            'created_at': raw.get('created_at')}


def fetch_issue(owner, repo, number):
    status, _, raw = _request('GET', f'/repos/{owner}/{repo}/issues/{number}')
    _check(status, f'Issue {owner}/{repo}#{number}')
    if status != 200:
        raise GitHubError(f'GitHub returned {status} for issue '
                          f'{owner}/{repo}#{number}.', status=status)
    if 'pull_request' in raw:
        raise GitHubError(f'{owner}/{repo}#{number} is a pull request, not an issue.')
    return _to_issue(owner, repo, raw)


def fetch_issues(owner, repo, max_issues=100, state='all'):
    issues = []
    params = {'state': state, 'per_page': 100, 'sort': 'created', 'direction': 'desc'}
    url = API + f'/repos/{owner}/{repo}/issues?' + urllib.parse.urlencode(params)
    while url and len(issues) < max_issues:
        status, headers, batch = _request_url('GET', url)
        _check(status, f'Repository {owner}/{repo}')
        if status != 200:
            msg = batch.get('message') if isinstance(batch, dict) else str(batch)[:200]
            raise GitHubError(f'GitHub returned {status} listing issues for '
                              f'{owner}/{repo}: {msg}', status=status)
        if not batch:
            break
        for raw in batch:
            if 'pull_request' in raw:   # the issues endpoint also lists PRs
                continue
            issues.append(_to_issue(owner, repo, raw))
            if len(issues) >= max_issues:
                break
        url = _next_link(headers)
    return issues


def apply_labels(owner, repo, number, labels):
    if not settings.GITHUB_TOKEN:
        raise TokenMissing('Applying labels writes to GitHub and needs a token. '
                           'Start the backend with GITHUB_TOKEN=<a GitHub token '
                           'with issues write access on this repo> and retry.')
    status, _, raw = _request('POST', f'/repos/{owner}/{repo}/issues/{number}/labels',
                              payload={'labels': labels})
    if status not in (200, 201):
        raise GitHubError(f'GitHub rejected the labels ({status}): '
                          f'{str(raw)[:200]}', status=status)
    return [l['name'] for l in raw]
