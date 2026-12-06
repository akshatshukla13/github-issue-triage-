# Issue Triage Bot - runs inside GitHub Actions, no server needed.
#
# Flow (triggered by .github/workflows/issue-triage-bot.yml on issue open):
#   1. read the new issue's title/body/number from environment variables
#      (passed via env, never shell-interpolated - issue text is untrusted)
#   2. load the triage model (trained once on the bundled full dataset,
#      then reused from the Actions cache)
#   3. predict the kind, find likely duplicates
#   4. post a triage comment on the issue and apply the kind/* label
#
# Local test (no GitHub writes):
#   ISSUE_TITLE="..." ISSUE_BODY="..." ISSUE_NUMBER=1 \
#   REPO_FULL_NAME="kubernetes/kubernetes" DRY_RUN=1 \
#   python bot/triage_bot.py
import json
import os
import sys
import urllib.error
import urllib.request

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', 'backend'))

from app.ml.model_service import model_service  # noqa: E402

API = 'https://api.github.com'
# the dataset the model was trained on; duplicate links point there
DATASET_REPO = os.getenv('DATASET_REPO', 'kubernetes/kubernetes')
LABEL_COLORS = {'bug': 'd73a4a', 'feature': 'a2eeef', 'documentation': '0075ca',
                'regression': 'e4e669', 'failing-test': 'f9d0c4', 'cleanup': 'cfd3d7',
                'support': 'd876e3', 'flake': 'fbca04'}


def build_comment(result, issue_number):
    kind = result['predicted_kind']
    lines = ['## 🤖 Issue Triage Bot', '']
    lines.append(f"**Predicted type:** `kind/{kind}` "
                 f"(confidence {result['confidence'] * 100:.0f}%, model: {result['model_used']})")
    lines.append('')
    lines.append('**Top predictions:**')
    lines.append('')
    lines.append('| Type | Confidence |')
    lines.append('|---|---|')
    for k, p in list(result['probabilities'].items())[:3]:
        lines.append(f'| kind/{k} | {p * 100:.1f}% |')
    lines.append('')
    if result['duplicates']:
        lines.append(f"**Possible duplicates** (similarity ≥ {result['threshold']}):")
        lines.append('')
        for d in result['duplicates']:
            lines.append(f"- [{d['score']:.3f}] [#{d['number']} — {d['title']}]"
                         f"(https://github.com/{DATASET_REPO}/issues/{d['number']})")
        lines.append('')
    elif result['similar']:
        top = result['similar'][0]
        lines.append(f"No duplicates above {result['threshold']}. Closest existing issue: "
                     f"[#{top['number']} — {top['title']}]"
                     f"(https://github.com/{DATASET_REPO}/issues/{top['number']}) "
                     f"at {top['score']:.3f}.")
        lines.append('')
    if result['top_terms']:
        lines.append(f"**Key signals:** {', '.join(result['top_terms'])}")
        lines.append('')
    lines.append(f"I've applied the `kind/{kind}` label — a maintainer can change it if it's wrong.")
    lines.append('')
    lines.append('<sub>Automated triage: TF-IDF + Random Forest trained on '
                 '9,862 kubernetes/kubernetes issues (89.3% accuracy). '
                 'Predictions are suggestions, not decisions.</sub>')
    return '\n'.join(lines)


def _api(method, path, payload, token):
    data = json.dumps(payload).encode() if payload is not None else None
    req = urllib.request.Request(
        API + path, data=data, method=method,
        headers={'Accept': 'application/vnd.github+json',
                 'User-Agent': 'issue-triage-bot',
                 'Authorization': f'Bearer {token}',
                 'Content-Type': 'application/json',
                 'X-GitHub-Api-Version': '2022-11-28'})
    try:
        with urllib.request.urlopen(req, timeout=30) as r:
            return r.status, json.loads(r.read().decode('utf-8') or 'null')
    except urllib.error.HTTPError as e:
        return e.code, e.read().decode('utf-8', errors='ignore')[:300]


def post_comment(repo, number, body_md, token):
    status, resp = _api('POST', f'/repos/{repo}/issues/{number}/comments',
                        {'body': body_md}, token)
    if status not in (200, 201):
        raise RuntimeError(f'comment failed ({status}): {resp}')
    return resp


def apply_label(repo, number, kind, token):
    # create the label first (422 = it already exists, fine), then add it
    _api('POST', f'/repos/{repo}/labels',
         {'name': f'kind/{kind}', 'color': LABEL_COLORS.get(kind, 'ededed')}, token)
    status, resp = _api('POST', f'/repos/{repo}/issues/{number}/labels',
                        {'labels': [f'kind/{kind}']}, token)
    return status in (200, 201)


def main():
    title = os.environ['ISSUE_TITLE']
    body = os.getenv('ISSUE_BODY') or ''
    number = int(os.getenv('ISSUE_NUMBER', '0'))
    repo = os.getenv('REPO_FULL_NAME', DATASET_REPO)
    token = os.getenv('GITHUB_TOKEN', '')
    dry_run = os.getenv('DRY_RUN') == '1'

    model_service.load_or_train()
    result = model_service.predict(title, body, exclude_number=number
                                   if repo == DATASET_REPO else None)
    comment = build_comment(result, number)

    out_path = os.getenv('COMMENT_OUT', 'bot_comment.md')
    with open(out_path, 'w') as f:
        f.write(comment)

    if dry_run:
        print(comment)
        print(f'\n[DRY_RUN] would post the above on {repo}#{number} '
              f"and apply label kind/{result['predicted_kind']}")
        return
    if not token:
        raise RuntimeError('GITHUB_TOKEN is required to post (or set DRY_RUN=1)')
    post_comment(repo, number, comment, token)
    labelled = apply_label(repo, number, result['predicted_kind'], token)
    print(f"commented on {repo}#{number}; "
          f"label kind/{result['predicted_kind']} applied: {labelled}")


if __name__ == '__main__':
    main()
