# Issue Triage Bot - GENERATED for one specific repository.
#
# This file was produced by the GitHub Issue Triage app's Bot Generator:
# it gave the app a repo link, the app fetched that repo's issues,
# trained a model on its labels, and packaged this bot together with the
# trained model (bot/model/triage_bundle.joblib). No training happens in
# GitHub Actions - the bot only loads the bundle and predicts, so runs
# take seconds.
#
# Local test (no GitHub writes):
#   ISSUE_TITLE="..." ISSUE_BODY="..." DRY_RUN=1 python3 bot/triage_bot.py
import json
import os
import re
import urllib.error
import urllib.request
from pathlib import Path

import joblib
import numpy as np
from sklearn.metrics.pairwise import cosine_similarity

BOT_DIR = Path(__file__).resolve().parent
BUNDLE_PATH = BOT_DIR / 'model' / 'triage_bundle.joblib'
API = 'https://api.github.com'
THRESHOLD = float(os.getenv('DUPLICATE_THRESHOLD', '0.65'))

# --- text cleaning: identical to the pipeline the model was trained with ---
STOP_WORDS = set("a about above after again against all am an and any are as at be because been before being below between both but by could did do does doing down during each few for from further had has have having he her here hers herself him himself his how i if in into is it its itself let me more most my nor of on once only or other our ours ourselves out over own s same she should so some such t than that the their theirs them themselves then there these they this those through to too under until up very was we were what when where which while who whom why with would you your yours yourself yourselves".split())
_TOKEN_RE = re.compile(r'\b[a-z]+\b')


def clean_text(text):
    text = re.sub(r'<details>.*?</details>', ' ', str(text), flags=re.DOTALL | re.IGNORECASE)
    text = re.sub(r'```.*?```', ' ', text, flags=re.DOTALL)
    text = re.sub(r'<!--.*?-->', ' ', text, flags=re.DOTALL)
    text = re.sub(r'<[^>]+>', ' ', text)
    text = text.lower()
    text = re.sub(r'http\S+|www\.\S+', ' ', text)
    text = re.sub(r'[^a-z\s]', ' ', text)
    tokens = _TOKEN_RE.findall(text)
    return ' '.join(t for t in tokens if t not in STOP_WORDS and len(t) > 2)


def triage(bundle, title, body):
    vec = bundle['vectorizer'].transform([clean_text(f'{title} {body or ""}')])
    out = {'mode': bundle['mode']}
    if bundle['mode'] == 'classifier':
        clf = bundle['clf']
        label = str(clf.predict(vec)[0])
        proba = clf.predict_proba(vec)[0]
        probabilities = {str(c): round(float(p), 4)
                         for c, p in zip(clf.classes_, proba)}
        out['predicted_label'] = label
        out['confidence'] = probabilities.get(label, 0.0)
        out['probabilities'] = dict(sorted(probabilities.items(), key=lambda kv: -kv[1]))
    sims = cosine_similarity(vec, bundle['corpus_matrix']).flatten()
    order = np.argsort(sims)[::-1][:5]
    nums, titles = bundle['corpus_numbers'], bundle['corpus_titles']
    out['duplicates'] = [{'number': int(nums[i]), 'title': str(titles[i]),
                          'score': round(float(sims[i]), 3)}
                         for i in order if sims[i] >= THRESHOLD]
    out['similar'] = [{'number': int(nums[i]), 'title': str(titles[i]),
                       'score': round(float(sims[i]), 3)} for i in order]
    arr = vec.toarray()[0]
    names = np.array(bundle['vectorizer'].get_feature_names_out())
    out['top_terms'] = [str(names[i]) for i in np.argsort(arr)[::-1][:8] if arr[i] > 0]
    out['threshold'] = THRESHOLD
    return out


def build_comment(bundle, r, repo):
    lines = ['## 🤖 Issue Triage Bot', '']
    if r['mode'] == 'classifier':
        lines.append(f"**Predicted label:** `{r['predicted_label']}` "
                     f"(confidence {r['confidence'] * 100:.0f}%)")
        lines += ['', '**Top predictions:**', '', '| Label | Confidence |', '|---|---|']
        for k, p in list(r['probabilities'].items())[:3]:
            lines.append(f'| {k} | {p * 100:.1f}% |')
        lines.append('')
    else:
        lines.append('This repo did not have enough labelled issues to train a '
                     'type classifier, so this bot only checks for duplicates.')
        lines.append('')
    if r['duplicates']:
        lines.append(f"**Possible duplicates** (similarity ≥ {r['threshold']}):")
        lines.append('')
        for d in r['duplicates']:
            lines.append(f"- [{d['score']:.3f}] [#{d['number']} — {d['title']}]"
                         f"(https://github.com/{repo}/issues/{d['number']})")
        lines.append('')
    elif r['similar']:
        top = r['similar'][0]
        lines.append(f"No duplicates above {r['threshold']}. Closest existing issue: "
                     f"[#{top['number']} — {top['title']}]"
                     f"(https://github.com/{repo}/issues/{top['number']}) "
                     f"at {top['score']:.3f}.")
        lines.append('')
    if r['top_terms']:
        lines.append(f"**Key signals:** {', '.join(r['top_terms'])}")
        lines.append('')
    if r['mode'] == 'classifier':
        lines.append(f"I've applied the `{r['predicted_label']}` label — "
                     'a maintainer can change it if it is wrong.')
        lines.append('')
    m = bundle.get('metrics', {})
    acc = f", holdout accuracy {m['accuracy'] * 100:.1f}%" if m.get('accuracy') else ''
    lines.append(f"<sub>Automated triage bot generated for {bundle['repo']} "
                 f"({m.get('issues_used', '?')} issues, trained {bundle['trained_at'][:10]}{acc}). "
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


def main():
    title = os.environ['ISSUE_TITLE']
    body = os.getenv('ISSUE_BODY') or ''
    number = int(os.getenv('ISSUE_NUMBER', '0'))
    repo = os.getenv('REPO_FULL_NAME', '')
    token = os.getenv('GITHUB_TOKEN', '')
    dry_run = os.getenv('DRY_RUN') == '1'

    bundle = joblib.load(BUNDLE_PATH)
    repo = repo or bundle['repo']
    result = triage(bundle, title, body)
    comment = build_comment(bundle, result, repo)
    with open(os.getenv('COMMENT_OUT', 'bot_comment.md'), 'w') as f:
        f.write(comment)

    if dry_run:
        print(comment)
        print(f"\n[DRY_RUN] would post the above on {repo}#{number}")
        return
    if not token:
        raise RuntimeError('GITHUB_TOKEN is required to post (or set DRY_RUN=1)')
    status, resp = _api('POST', f'/repos/{repo}/issues/{number}/comments',
                        {'body': comment}, token)
    if status not in (200, 201):
        raise RuntimeError(f'comment failed ({status}): {resp}')
    labelled = False
    if result['mode'] == 'classifier':
        label = result['predicted_label']
        _api('POST', f'/repos/{repo}/labels', {'name': label, 'color': 'ededed'}, token)
        status, _ = _api('POST', f'/repos/{repo}/issues/{number}/labels',
                         {'labels': [label]}, token)
        labelled = status in (200, 201)
    print(f'commented on {repo}#{number}; label applied: {labelled}')


if __name__ == '__main__':
    main()
