# GitHub Issue Triage — a working triage tool (FastAPI + React)

Built from the **GitHub Issue Triage** notebook (`kubernetes/kubernetes`
issues), and built to be **actually used by a maintainer**, not just demoed:

1. **Fetch any real GitHub issue by URL** → the app pulls it from the GitHub
   API, predicts its type, finds likely duplicates, and puts it in a
   **review queue**.
2. **Sync a repository** → its recent issues are stored locally, added to
   the duplicate-search corpus, and triaged into the queue in bulk.
3. **Human in the loop** → in the queue you *confirm*, *correct*, or
   *dismiss* each prediction. Corrections export as CSV training data.
4. **Write back to GitHub** → with a token configured, one click applies the
   predicted `kind/*` label to the real issue on GitHub.
5. **Webhook** → point a repo's webhook at the backend and every newly
   opened issue is triaged automatically.
6. **Bot Generator (the main loop)** → paste *any* repo link into the
   Generator page: the app fetches that repo's issues, learns **its**
   label scheme, trains a model on it, and hands back a zip — workflow +
   bot + trained model — that you add to that repo. From then on, new
   issues in *that* repo are triaged by *its own* bot. Repos without
   enough labelled issues still get a duplicates-only bot, with the
   reason stated in the package.

The ML is the notebook's pipeline, unchanged: clean text → TF-IDF
(3,000 features, unigrams + bigrams) → classifiers. Random Forest is the
default (the notebook's `select_model('accuracy')` pick, **89.28% accuracy**
on the full dataset); all 4 notebook models are served live so you can
compare them on the same issue. Duplicates = cosine similarity, threshold
**0.65** (the notebook's elbow choice).

Verified live while building this: fetching the real issue
`kubernetes/kubernetes#113766` predicted **failing-test with confidence
1.0** — matching its actual maintainer label — and flagged #113767/#113765
as duplicates at score 1.0, the same cluster the notebook found.

## Run it manually (2 terminals)

**Terminal 1 — backend (FastAPI, port 8000):**

```bash
cd github-issue-triage/backend
python -m venv venv
source venv/bin/activate        # Windows: venv\Scripts\activate
pip install -r requirements.txt
uvicorn app.main:app --reload --port 8000
```

First start trains all 4 models on the **full 9,862-issue dataset**
(bundled, gzipped) — expect ~35 seconds once; the trained model is saved
to `backend/models/` and later starts are instant.
Check: http://localhost:8000/api/v1/health → `"model_ready": true`.
API docs: http://localhost:8000/docs

**Terminal 2 — frontend (React, port 5173):**

```bash
cd github-issue-triage/frontend
npm install
npm run dev
```

Open **http://localhost:5173**. Keep both terminals running.

> Fast dev start (1,252-issue sample instead of the full dataset):
> `DATASET_PATH=data/sample_issues.csv uvicorn app.main:app --reload --port 8000`
> (delete `backend/models/triage_model.joblib` first so it retrains.)

> Docker alternative: `docker compose up --build` from the project root.

## Using it for real

- **No token needed** for reading public repos (GitHub allows 60 API
  requests/hour unauthenticated — fine for triage sessions).
- **To apply labels back to GitHub** (and raise the limit to 5,000/hr),
  start the backend with a token that has issues write access on the repo:
  ```bash
  GITHUB_TOKEN=<your-token> uvicorn app.main:app --reload --port 8000
  ```
- **Webhook auto-triage:** in your repo → Settings → Webhooks → Add webhook:
  payload URL `https://<your-host>/api/v1/github/webhook`, content type
  `application/json`, event "Issues". If you also start the backend with
  `GITHUB_WEBHOOK_SECRET=<secret>`, signatures are verified and the same
  secret goes in the webhook form. (For localhost testing, expose the
  backend with a tunnel such as `ngrok http 8000`.)
- **Corrections loop:** Queue page → *Export corrections CSV* → append the
  rows to a training CSV → retrain with `scripts/train_model.py`.


## Use it as a GitHub bot — fork it, open an issue, get a triage comment

No server, no webhook setup: the bot runs **inside GitHub Actions**
(`.github/workflows/issue-triage-bot.yml` + `bot/triage_bot.py`).

1. Push this project to a GitHub repository of yours (or fork it).
2. In the fork, turn two things on (both are **off by default in forks**):
   - **Settings → General → Features → Issues** ✓
   - **Actions tab → enable workflows**
3. Create a new issue with a real title + body.
4. Wait ~1 minute on the first run (install + one-time model training;
   the trained model is cached, later runs are fast). The bot will:
   - comment a triage report on your issue, and
   - apply the predicted `kind/*` label (creating the label if needed).

Real output (verified in a local dry-run of the exact bot code):

> ## 🤖 Issue Triage Bot
> **Predicted type:** `kind/failing-test` (confidence 62%, model: Random Forest)
>
> **Possible duplicates** (similarity ≥ 0.65):
> - [0.833] #109723 — [Failing test] ci-crio-cgroupv1-node-e2e-conformance
> - [0.720] #133099 — [Failing test] ci-crio-cgroupv1-node-e2e-conformance-canary …
>
> **Key signals:** node conformance, cgroupv node, failing, crio, conformance

Notes: the workflow runs with least privilege (`contents: read`,
`issues: write`, using the automatic `GITHUB_TOKEN` — no secrets to
configure), issue text is passed to the bot through environment variables
(never shell-interpolated), and the same bot also powers the optional
webhook mode in the web app. Test the bot without GitHub:
`ISSUE_TITLE="..." ISSUE_BODY="..." DRY_RUN=1 python bot/triage_bot.py`.

## Features

| Page | What it does |
|---|---|
| Dashboard | Dataset stats, label distribution + model accuracy charts, queue/sync status |
| Triage an Issue | Predict type with per-class confidence, strongest words, duplicates; switch between all 4 classifiers live (linear models often read short title-only issues better — the notebook's own warning) |
| GitHub | Connection status, triage a real issue by URL, apply predicted label on GitHub, sync a repo (stored + corpus + queued) |
| Bot Generator | Paste a repo link → background job fetches + trains + packages a repo-specific bot zip (live stage updates, classes + holdout accuracy shown, then download) |
| Triage Queue | Confirm / correct / dismiss predictions; filter by status; export corrections CSV |
| Batch CSV | Upload a `title,body` CSV, triage every row, download results |
| Duplicates Explorer | Threshold slider; top duplicate pairs (chunked all-pairs — no ~770 MB similarity matrix) |
| Models | 4-model benchmarks + 5-fold CV, `select_model(priority)` demo, confusion matrix + per-class report |
| Issues Explorer | Search + filter + paginate the loaded dataset |
| History | Every prediction, stored in SQLite |

## Project structure

```
github-issue-triage/
├── README.md
├── docker-compose.yml
├── .github/workflows/issue-triage-bot.yml   # the fork-mode bot trigger
├── bot/                    # triage_bot.py + its (ML-only) requirements
├── backend/
│   ├── Dockerfile, requirements.txt, .env.example
│   ├── app/
│   │   ├── main.py                 # FastAPI app, CORS, lifespan (load/train)
│   │   ├── core/config.py          # settings incl. GITHUB_TOKEN / webhook secret
│   │   ├── api/v1/endpoints/       # health, triage, github, queue, duplicates,
│   │   │                           # models, issues, stats, history
│   │   ├── schemas/                # pydantic request/response models
│   │   ├── services/
│   │   │   ├── github_service.py   # GitHub REST API (stdlib urllib, cursor pagination)
│   │   │   ├── generator_service.py # repo link -> train -> bot package (background jobs)
│   │   │   └── dataset_service.py  # explorer / stats queries
│   │   ├── templates/triage_bot_template.py  # the standalone bot shipped in generated packages
│   │   ├── generated/              # generator job output (zips), runtime-created
│   │   ├── db/database.py          # SQLite: history, synced_issues, queue_items
│   │   └── ml/
│   │       ├── preprocessing.py    # clean_text + kind/* extraction (notebook §2–3)
│   │       ├── model_service.py    # TF-IDF + 4 classifiers, predict, duplicates, corpus append
│   │       └── benchmarks.py       # verified full-dataset results (notebook §5–7)
│   ├── scripts/train_model.py      # full training run + optional 5-fold CV
│   ├── data/
│   │   ├── kubernetes_issues.csv.gz  # FULL dataset: 9,862 real issues (default)
│   │   ├── sample_issues.csv         # 1,252-issue sample for fast dev starts
│   │   └── triage_history.db         # created at runtime (SQLite)
│   ├── models/                       # trained model saved here at runtime
│   └── tests/                        # pytest: preprocessing, API, webhook + queue
└── frontend/
    ├── Dockerfile, package.json, vite.config.js   # dev proxy /api -> :8000
    └── src/
        ├── api/                    # axios client + endpoint functions
        ├── components/             # layout/Navbar, common/StatCard, KindBadge
        ├── pages/                  # Dashboard, Triage, GitHub, Queue, BatchTriage,
        │                           # Duplicates, Models, Issues, History
        ├── hooks/, utils/, styles/
```

## API summary

| Method | Endpoint | Description |
|---|---|---|
| GET | `/api/v1/health` | status + model readiness |
| POST | `/api/v1/triage` | `{title, body, model?, threshold?}` → kind, probabilities, top terms, duplicates |
| POST | `/api/v1/triage/batch` | CSV upload → one result per row |
| POST | `/api/v1/github/fetch-issue` | `{url}` or `{owner, repo, number}` → real issue + triage + queued |
| POST | `/api/v1/github/sync` | `{owner, repo, max_issues, state, triage}` → store + corpus + queue |
| GET | `/api/v1/github/status` | token configured?, synced repos, webhook info |
| POST | `/api/v1/github/apply-labels` | apply labels on GitHub (needs `GITHUB_TOKEN`) |
| POST | `/api/v1/github/webhook` | GitHub "issues opened" events → auto-triage into queue |
| POST | `/api/v1/generator/jobs` | `{repo, max_issues, label_prefix?, min_label_examples}` → start a generator job (202) |
| GET | `/api/v1/generator/jobs/{id}` | job status + stage + metrics (classes, accuracy) |
| GET | `/api/v1/generator/jobs/{id}/download` | the generated bot package (.zip) |
| GET | `/api/v1/queue?status=pending` | review queue + counts |
| POST | `/api/v1/queue/{id}/decision` | `{action: confirm\|correct\|dismiss, corrected_kind?}` |
| GET | `/api/v1/queue/export-corrections` | corrections as training CSV |
| GET | `/api/v1/duplicates/pairs?threshold=0.65` | top duplicate pairs (chunked) |
| GET | `/api/v1/models`, `/api/v1/models/select`, `/api/v1/models/confusion-matrix` | benchmarks + selection rule |
| GET | `/api/v1/issues`, `/api/v1/stats`, `/api/v1/history` | explorer, stats, history |

## Tests

```bash
cd backend && pytest            # 5 tests: preprocessing, API smoke, URL parse, webhook→queue→correction→export
cd frontend && npm run build    # production build check
```

## Results from the original notebook (full dataset)

| Model | Accuracy | F1 (weighted) | CV F1 |
|---|---|---|---|
| Naive Bayes | 83.86% | 0.8019 | 0.8021 |
| SVM (Linear) | 87.31% | 0.8569 | 0.8505 |
| **Random Forest** | **89.28%** | **0.8768** | **0.8731** |
| Logistic Regression | 86.90% | 0.8413 | 0.8381 |

Selection rule: `accuracy → Random Forest`, `speed → SVM (Linear)`,
`balanced → Naive Bayes`. Known limitation (kept honest from the notebook):
`documentation` (90 examples) and `regression` (12) score ~0 in the
notebook run — too few labelled examples. The queue's correction export is
exactly how a maintainer grows those classes over time.

## Deliberate engineering choices

- **Full dataset by default**, gzipped (7.6 MB) — the sample is only a
  fast-start option.
- **Chunked duplicate search**: a dense 9,829×9,829 similarity matrix
  would need ~770 MB RAM; pairs are computed in row blocks (~4 s total).
- **GitHub transport is stdlib `urllib`**: honours `http(s)_proxy` env
  vars, no extra dependency, nothing to break. List calls use GitHub's
  **cursor pagination** — big repos reject `?page=11+` with 422, found
  and fixed while testing the generator on kubernetes itself.
- **Generated bots ship the trained model**, not the training data:
  Actions runs take seconds and never retrain. Their requirements pin
  the scikit-learn version the model was trained with.
- **Stopwords**: built-in English list instead of the notebook's NLTK
  download, so the API starts offline.
- Synced issues join the duplicate corpus immediately (no retrain
  needed); the classifier itself only changes when you retrain.
