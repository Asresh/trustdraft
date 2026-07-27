# TrustDraft

**Draft answers to security & vendor-assessment questionnaires from your own approved answer library — bring your own AI key, run it locally, keep every answer on your machine.**

TrustDraft is for the **sales/solutions engineers, pre-sales teams, and GRC analysts** at B2B software vendors who get handed inbound security questionnaires (SIG Lite, CAIQ, custom vendor-assessment spreadsheets) and have to answer 100–300 questions per deal. It removes the soul-crushing part — hunting through old questionnaires and wikis for the "approved" wording — by matching each incoming question against your library of prior Q&A and drafting a response, each one flagged **high / medium / low confidence** so a human knows exactly what to review. Enterprise tools that do this (Loopio, Responsive) start around **$20,000/year**; TrustDraft is MIT-licensed, self-hosted, and runs on a single AI API key.

> **Why an LLM (and not just search):** incoming questions are phrased differently every time — *"Do you encrypt data at rest?"* vs. *"Describe your storage-layer encryption controls."* TrustDraft retrieves the closest library entries with BM25, then uses the LLM to **adapt** the best prior answer to the new phrasing and self-assess how well the library actually covers the question. Pure keyword tools can't do the paraphrase-and-adapt step.

---

## Table of contents

1. [Screenshots](#screenshots)
2. [Features](#features)
3. [Tech stack & architecture](#tech-stack--architecture)
4. [Prerequisites](#prerequisites)
5. [Getting an AI API key](#getting-an-ai-api-key)
6. [Setup](#setup)
7. [Environment variables](#environment-variables)
8. [Usage walkthrough](#usage-walkthrough)
9. [API reference](#api-reference)
10. [Cost expectations](#cost-expectations)
11. [Troubleshooting](#troubleshooting)
12. [Known limitations](#known-limitations)
13. [Project structure](#project-structure)
14. [Contributing](#contributing)
15. [License](#license)

---

## Screenshots

All screenshots below are captured from the running app in **demo mode** (no API key — answers are reused from the closest library entry). With a real key, drafts are LLM-adapted to each question but the UI is identical.

### First run — the draft screen

Paste questions (one per line); numbered lists are handled automatically. The amber banner shows the app is in demo mode.

![TrustDraft draft screen on first run, showing an empty questionnaire form with name and questions fields](docs/screenshots/01-draft-empty.png)

### Loading

While drafting, TrustDraft shows progress for the batch of questions.

![Loading spinner reading "Drafting answers for 5 questions…"](docs/screenshots/03-loading.png)

### Results — drafted answers with confidence flags

Each question gets a drafted answer, a confidence badge (green = high, amber = needs review, red = low/human-required), the library sources it used, and a one-line rationale. Answers are editable inline and can be approved.

![Results screen listing five drafted questionnaire answers, each with a confidence badge, editable answer text, and Approve button](docs/screenshots/04-results.png)

### Answer library

Manage your approved Q&A — search, add, edit, delete. This is what the AI draws from. Seeded with 45 realistic demo entries on first run.

![Answer library screen showing categorized approved Q&A entries with edit and delete controls](docs/screenshots/06-library.png)

### Error state

Every failure — a missing/invalid key, a provider outage, a not-found record — surfaces as a clean, human-readable message with a retry, never a stack trace.

![Error banner reading "Something went wrong — Questionnaire 999999 was not found" with a Retry button](docs/screenshots/08-error.png)

### Main flow (animated)

![Animated walkthrough: filling in the questionnaire form, loading, and the populated results screen](docs/screenshots/demo.gif)

---

## Features

- **Paste-and-draft**: paste a questionnaire (or type questions one per line), get a drafted answer for every question in one pass. Leading list numbers (`1.`, `2)`, `- `, `Q1:`) are stripped automatically.
- **Confidence flagging**: every answer is rated `high` / `medium` / `low` so reviewers know where to spend attention. No supporting library entry ⇒ never "high".
- **Grounded, not hallucinated**: the model is instructed to answer only from your library and to mark gaps as low-confidence "needs a human" rather than inventing compliance claims.
- **Answer library management**: full CRUD + search over your approved Q&A, with categories and tags. Bulk JSON import endpoint for migrating an existing library.
- **Human-in-the-loop review**: edit any draft inline, mark it approved; approvals and edits are persisted.
- **CSV export**: one click to export a questionnaire (question, final/draft answer, confidence, status, rationale) for pasting back into the customer's spreadsheet.
- **Demo mode**: with no API key configured, the app is fully clickable — it reuses the closest library answer offline (no network, no cost), so the first run looks populated and real.
- **Provider-agnostic**: the AI is behind a one-method interface. Anthropic ships as the reference provider; swapping in another is one file.
- **Embedding-free retrieval**: BM25 keyword retrieval means **no second API key and no vector database** — the "bring your own (single) LLM key" promise holds.
- **Cost controls**: per-request output-token cap, max-questions-per-submission cap, configurable model, and per-question retrieval depth — all via env vars.
- **Safe by default**: the API key lives only in the backend environment and is never sent to the browser, logged, or returned in any response. Input validation on every endpoint, rate limiting, and sensible CORS.

---

## Tech stack & architecture

| Layer      | Choice                                                            |
| ---------- | ----------------------------------------------------------------- |
| Frontend   | React 18 + Vite 5 + TypeScript + Tailwind CSS 3                   |
| Backend    | FastAPI (Python) + Uvicorn                                        |
| Storage    | SQLite (zero-setup; swap `DATABASE_URL` for Postgres, no code change) |
| Retrieval  | BM25 (`rank-bm25`, pure Python — no embeddings, no vector DB)     |
| AI         | Anthropic Messages API, abstracted behind a swappable provider    |
| Rate limit | slowapi                                                           |
| Container  | Docker + docker-compose (nginx serves the built frontend and proxies `/api`) |

**Why FastAPI (Python) over Express (Node)?** The load-bearing work here is retrieval and prompt orchestration: BM25 (`rank-bm25`), CSV parsing, and structured tool-use are all cleaner and better-supported in Python, and the Anthropic Python SDK is first-class. The frontend is the only place Node is needed, and Vite covers that.

### How a questionnaire is answered

```
Browser (React)
   │  POST /api/questionnaires  { name, raw_text }
   ▼
FastAPI ── validate ──▶ split into questions
   │
   ▼  for each question:
   ├─ BM25 retrieve top-K library entries        (app/retrieval.py)
   ├─ LLMProvider.draft_answer(question, candidates)   (app/providers/*)
   │     Anthropic → forced tool-use returns {answer, confidence, sources, rationale}
   │     Mock (demo) → reuse closest library answer, confidence from word-overlap
   ├─ normalise: drop sources that weren't candidates; downgrade "high" if no support
   └─ persist QuestionItem
   ▼
SQLite  ◀── questionnaire + items
   │
   ▼  QuestionnaireOut (+ demo_mode flag)
Browser renders confidence-flagged, editable answers
```

The **API key never leaves the backend.** The frontend only ever sees drafted answers and a boolean `has_api_key` from `/api/health`.

---

## Prerequisites

You need **either** Docker **or** the manual (Python + Node) toolchain.

| Tool           | Version         | For                          |
| -------------- | --------------- | ---------------------------- |
| Docker         | 24+ (with Compose v2) | One-command startup    |
| Python         | 3.11+ (works on 3.9+) | Manual backend         |
| Node.js        | 20+ (LTS)       | Manual frontend build/dev    |
| npm            | 10+             | Frontend dependencies        |

An Anthropic API key is **optional** — without one the app runs in demo mode.

---

## Getting an AI API key

TrustDraft uses the **Anthropic Claude API** by default.

1. Sign up at **https://console.anthropic.com**.
2. Add a small amount of credit under **Billing** (usage is pay-as-you-go; there's no perpetual free tier, but new accounts often get trial credit).
3. Create a key under **Settings → API Keys** — it appears once, starting with `sk-ant-...`. Copy it into your `.env` as `ANTHROPIC_API_KEY`.

**Cost is tiny for this workload** — roughly **half a cent to a cent per question** on the default model; see [Cost expectations](#cost-expectations). You can also point `AI_MODEL` at a cheaper model (e.g. `claude-haiku-4-5`) to cut that ~5×.

> Want to use a different provider (OpenAI, a local model, Bedrock, …)? Implement the one-method `LLMProvider` interface in [`backend/app/providers/`](backend/app/providers) and register it in `factory.py`. See [Contributing](#contributing).

---

## Setup

### Option A — Docker (recommended, one command)

```bash
git clone https://github.com/Asresh/trustdraft.git
```
```bash
cd trustdraft
```
```bash
cp .env.example .env
```
Now open `.env` and paste your key into `ANTHROPIC_API_KEY=` (or leave it blank to try demo mode first).
```bash
docker compose up --build
```

**What success looks like:** the backend logs `TrustDraft 0.1.0 started | provider=... seeded=45`, and both services report healthy. Open **http://localhost:8080** — you should see the draft screen with the demo banner (if no key) or a clean header (if a key is set). The API and its interactive docs are at **http://localhost:8000/docs**.

To stop: `Ctrl-C`, then `docker compose down`.

### Option B — Manual (Python + Node)

**Backend** (terminal 1):
```bash
cd backend
```
```bash
python3 -m venv .venv && source .venv/bin/activate
```
```bash
pip install -r requirements.txt
```
```bash
cp ../.env.example .env
```
```bash
uvicorn app.main:app --reload --port 8000
```
Success: `Uvicorn running on http://127.0.0.1:8000` and a log line `seeded=45` on first run. Check `curl http://localhost:8000/api/health`.

**Frontend** (terminal 2):
```bash
cd frontend
```
```bash
npm install
```
```bash
npm run dev
```
Success: `VITE ... ready`, then open **http://localhost:5173**. The dev server proxies `/api` to the backend on port 8000 automatically.

---

## Environment variables

Copy `.env.example` to `.env`. The `.env` file is git-ignored and must never be committed.

| Name                        | Required | Default                                   | Description                                                                 |
| --------------------------- | -------- | ----------------------------------------- | --------------------------------------------------------------------------- |
| `ANTHROPIC_API_KEY`         | No\*     | *(empty)*                                 | Your Anthropic key. **Blank ⇒ demo mode** (offline, no cost).               |
| `AI_PROVIDER`               | No       | `anthropic`                               | `anthropic` or `mock`. `mock` forces demo mode even with a key set.         |
| `AI_MODEL`                  | No       | `claude-sonnet-5`                         | Model name. Override to trade cost vs. quality (e.g. `claude-haiku-4-5`).   |
| `AI_MAX_OUTPUT_TOKENS`      | No       | `700`                                     | Hard cap on tokens generated per question (cost control).                   |
| `MAX_QUESTIONS_PER_REQUEST` | No       | `50`                                      | Reject questionnaires larger than this per submission.                      |
| `RETRIEVAL_TOP_K`           | No       | `5`                                       | How many library entries are retrieved as context per question.            |
| `AI_REQUEST_TIMEOUT`        | No       | `60`                                      | Per-provider-call timeout, seconds.                                         |
| `CORS_ORIGINS`              | No       | `http://localhost:5173,http://127.0.0.1:5173` | Comma-separated allowed browser origins.                                |
| `DATABASE_URL`              | No       | `sqlite:///./data/trustdraft.db`          | SQLAlchemy URL. Swap for Postgres etc. with no code change.                 |
| `SEED_DEMO_DATA`            | No       | `true`                                    | Seed the 45-entry demo library on first run if the library is empty.        |
| `RATE_LIMIT_DEFAULT`        | No       | `120/minute`                              | Global per-IP rate limit (slowapi syntax).                                  |
| `RATE_LIMIT_ANSWER`         | No       | `20/minute`                               | Tighter per-IP limit on the AI-answering endpoint.                          |
| `MOCK_LATENCY_MS`           | No       | `0`                                       | Demo-only artificial latency so the loading state is visible. No effect in real use. |
| `VITE_API_BASE_URL`         | No       | `/api`                                    | Build-time base URL the browser uses to reach the API.                      |

\* Not required to *run* — required only for real (non-demo) AI drafting.

---

## Usage walkthrough

1. **Add your answers to the library.** Go to **Library** → *Add entry*, or bulk-import via `POST /api/library/import`. The app ships seeded with 45 realistic demo entries so you can try it immediately.

   ![Answer library screen](docs/screenshots/06-library.png)

2. **Draft a questionnaire.** On the **Draft** screen, give it a name and paste the questions (one per line — *Load sample questions* fills in an example). Click **Draft answers**.

   ![Draft screen](docs/screenshots/01-draft-empty.png)

   With a name and the sample questions filled in, ready to draft:

   ![Draft screen with a name and five sample questions filled in](docs/screenshots/02-draft-filled.png)

3. **Review by confidence.** On the results screen, work top-down by the red/amber flags. Green = the library covered it well; amber = adapted, check it; red = little support, write it yourself. Edit any answer inline and click **Approve** when it's ready.

   ![Results screen with confidence badges and an approved answer](docs/screenshots/05-results-approved.png)

4. **Export.** Click **Export CSV** to download the questionnaire for pasting back into the customer's spreadsheet.

5. **Find it later.** The **History** tab lists every questionnaire you've drafted.

   ![Questionnaire history list](docs/screenshots/07-history.png)

---

## API reference

Base URL: `http://localhost:8000` (Docker exposes the same API behind `http://localhost:8080/api`). Interactive docs (OpenAPI/Swagger) at `/docs`.

All errors share one envelope and never leak internals:
```json
{ "error": { "code": "invalid_api_key", "message": "The AI provider rejected the configured API key. ..." } }
```

### `GET /api/health`
Returns status and configuration. **Exposes only a boolean `has_api_key` — never the key.**
```bash
curl http://localhost:8000/api/health
```
```json
{ "status": "ok", "provider": "mock", "model": "claude-sonnet-5",
  "demo_mode": true, "has_api_key": false, "library_size": 45 }
```

### Library

| Method | Path                     | Body / query                                | Returns            |
| ------ | ------------------------ | ------------------------------------------- | ------------------ |
| GET    | `/api/library`           | `?q=&limit=&offset=`                         | `LibraryEntry[]`   |
| POST   | `/api/library`           | `{question, answer, category?, tags?}`       | `LibraryEntry` 201 |
| GET    | `/api/library/{id}`      | —                                           | `LibraryEntry`     |
| PUT    | `/api/library/{id}`      | any subset of the fields                     | `LibraryEntry`     |
| DELETE | `/api/library/{id}`      | —                                           | `204`              |
| POST   | `/api/library/import`    | `{entries: LibraryEntry[]}`                  | `LibraryEntry[]` 201 |

```bash
curl -X POST http://localhost:8000/api/library \
  -H 'Content-Type: application/json' \
  -d '{"question":"Do you support SSO?","answer":"Yes, SAML and OIDC.","category":"Access Control","tags":"sso,saml"}'
```

### Questionnaires

| Method | Path                                            | Body                                          | Returns              |
| ------ | ----------------------------------------------- | --------------------------------------------- | -------------------- |
| POST   | `/api/questionnaires`                           | `{name, questions?: string[], raw_text?}`      | `Questionnaire` 201  |
| GET    | `/api/questionnaires`                           | —                                             | `QuestionnaireSummary[]` |
| GET    | `/api/questionnaires/{id}`                      | —                                             | `Questionnaire`      |
| PATCH  | `/api/questionnaires/{id}/items/{item_id}`      | `{final_answer?, status?}`                     | `QuestionItem`       |
| DELETE | `/api/questionnaires/{id}`                      | —                                             | `204`                |
| GET    | `/api/questionnaires/{id}/export.csv`           | —                                             | `text/csv`           |

Create + draft (the core AI call):
```bash
curl -X POST http://localhost:8000/api/questionnaires \
  -H 'Content-Type: application/json' \
  -d '{"name":"Globex Assessment","raw_text":"1. Do you encrypt data at rest?\n2. Is MFA required for admin access?"}'
```
```jsonc
{
  "id": 1, "name": "Globex Assessment", "demo_mode": false,
  "items": [
    { "id": 1, "position": 0, "question": "Do you encrypt data at rest?",
      "draft_answer": "Yes. All customer data is encrypted at rest using AES-256 ...",
      "confidence": "high", "rationale": "...", "source_ids": [6],
      "retrieval_score": 7.81, "final_answer": null, "status": "needs_review" }
  ]
}
```

Approve/edit an item, then export:
```bash
curl -X PATCH http://localhost:8000/api/questionnaires/1/items/1 \
  -H 'Content-Type: application/json' \
  -d '{"final_answer":"Yes — AES-256 at rest.","status":"approved"}'
```
```bash
curl -L -o answers.csv http://localhost:8000/api/questionnaires/1/export.csv
```

### Error codes

| HTTP | `code`                  | When                                                     |
| ---- | ----------------------- | -------------------------------------------------------- |
| 422  | `validation_error`      | Bad/empty input, too many questions, blank fields        |
| 404  | `not_found`             | Unknown library entry / questionnaire / item             |
| 429  | `rate_limited` / `provider_rate_limited` | Local rate limit / provider 429            |
| 503  | `missing_api_key`       | AI call attempted with no key configured                 |
| 502  | `invalid_api_key`       | Provider rejected the key (bad/revoked)                  |
| 504  | `provider_timeout`      | Provider took too long                                   |
| 502  | `provider_unavailable`  | Provider outage / connection failure / bad model         |
| 502  | `malformed_model_output`| Provider returned an unparseable response                |

---

## Cost expectations

A typical question sends ~1,000 input tokens (system prompt + top-5 library entries + the question) and generates ~150–250 output tokens.

| Model (`AI_MODEL`)      | Input $/1M | Output $/1M | ~ per question | ~ per 100-question questionnaire |
| ----------------------- | ---------- | ----------- | -------------- | -------------------------------- |
| `claude-sonnet-5` (default) | $3.00 (intro $2.00\*) | $15.00 (intro $10.00\*) | ~$0.006 | ~$0.60 |
| `claude-opus-5`         | $5.00      | $25.00      | ~$0.01         | ~$1.00                           |
| `claude-haiku-4-5`      | $1.00      | $5.00       | ~$0.002        | ~$0.20                           |

\* Sonnet 5 introductory pricing runs through 2026-08-31. **Demo mode is free** (no network calls). `AI_MAX_OUTPUT_TOKENS` caps the worst case per question. These are estimates — check the [Anthropic pricing page](https://www.anthropic.com/pricing) for current rates.

---

## Troubleshooting

| Symptom | Cause | Fix |
| ------- | ----- | --- |
| App shows a yellow **"Demo mode"** banner | No `ANTHROPIC_API_KEY` set (or `AI_PROVIDER=mock`) | Add your key to `.env` and restart. This is expected on first run. |
| `invalid_api_key` (HTTP 502) | Key is wrong, revoked, or has a typo/whitespace | Re-copy the key from the Anthropic console; ensure no trailing spaces. |
| `missing_api_key` (HTTP 503) | `AI_PROVIDER=anthropic` but key blank | Set the key, or set `AI_PROVIDER=mock` to run offline. |
| Frontend loads but every call fails with *"Could not reach the server"* | Backend not running, or wrong port | Start the backend; confirm `curl http://localhost:8000/api/health`. |
| CORS error in the browser console | Your frontend origin isn't in `CORS_ORIGINS` | Add it (e.g. `http://localhost:8080`) and restart the backend. |
| `provider_rate_limited` / `429` | Hit the provider's or the app's rate limit | Wait a moment; raise `RATE_LIMIT_ANSWER` for local limits. |
| `Too many questions (N). The limit is 50` | Questionnaire exceeds `MAX_QUESTIONS_PER_REQUEST` | Split it, or raise the env var. |
| Everything answers "low confidence / needs a human" | Library is empty or doesn't cover the topics | Add relevant entries to the Library; the AI only answers from what's there. |
| `docker compose up` fails to bind port 8080/8000 | Ports already in use | Stop the conflicting process or change the `ports:` mapping in `docker-compose.yml`. |

---

## Known limitations

- **Single-user, no authentication.** There are no accounts or per-user data isolation. Run it locally or behind your own auth/VPN — do not expose it to the public internet as-is.
- **BM25, not embeddings.** Retrieval is lexical. It's fast, embedding-free, and good for the security-questionnaire domain (lots of shared vocabulary), but it can miss purely semantic matches with no shared keywords. This is a deliberate trade to keep the single-key promise.
- **No file parsing.** You paste questions as text; it doesn't ingest `.xlsx`/`.docx`/PDF questionnaires directly (yet). Copy-paste from the spreadsheet works today.
- **In-memory retrieval index.** The BM25 index is rebuilt per request from all library entries. Fine for hundreds–low-thousands of entries; a very large library would want a persistent index.
- **The AI can still be wrong.** Confidence flags reduce risk but don't remove it — **a human must review before anything goes to a customer.** Low/medium answers especially.
- **SQLite by default.** Great for zero-setup and single-node use; point `DATABASE_URL` at Postgres for concurrent/multi-node deployments.

---

## Project structure

```
trustdraft/
├── docker-compose.yml        # one-command startup (frontend :8080, backend :8000)
├── .env.example              # documented config template (copy to .env)
├── backend/                  # FastAPI service
│   ├── app/
│   │   ├── main.py           # app wiring: CORS, rate limiting, error handlers, startup seed
│   │   ├── config.py         # env-driven settings (key read here, never exposed)
│   │   ├── db.py             # SQLite engine + session
│   │   ├── models.py         # ORM: library entries, questionnaires, question items
│   │   ├── schemas.py        # Pydantic request/response contracts + validation
│   │   ├── retrieval.py      # BM25 keyword retrieval (embedding-free)
│   │   ├── prompts.py        # shared prompt construction for LLM providers
│   │   ├── services.py       # orchestration: retrieve → draft → persist
│   │   ├── errors.py         # typed errors → clean HTTP responses (no stack traces)
│   │   ├── ratelimit.py      # shared slowapi limiter
│   │   ├── seed.py           # first-run demo-data seeding
│   │   ├── providers/        # swappable AI layer (base interface + anthropic + mock + factory)
│   │   └── routers/          # health, library, questionnaire endpoints
│   ├── data/                 # demo_library.json (seed) + SQLite db (git-ignored)
│   ├── tests/                # pytest unit + integration suite (AI mocked)
│   ├── requirements.txt      # runtime deps
│   └── Dockerfile
├── frontend/                 # React + Vite + TS + Tailwind
│   ├── src/
│   │   ├── api.ts            # typed API client with clean error handling
│   │   ├── types.ts          # shared TS types
│   │   ├── components/       # ConfidenceBadge, QuestionCard, Layout, Spinner, ErrorBanner
│   │   └── pages/            # Draft, Results, Library, History
│   ├── nginx.conf            # serves the SPA + proxies /api in Docker
│   └── Dockerfile            # multi-stage: build with Node, serve with nginx
└── docs/screenshots/         # images used in this README
```

---

## Contributing

Contributions welcome. To get set up, follow [Option B — Manual](#option-b--manual-python--node).

**Run the backend tests** (AI is mocked — no key or network needed):
```bash
cd backend && source .venv/bin/activate
```
```bash
pip install -r requirements-dev.txt && pytest
```

**Type-check / build the frontend:**
```bash
cd frontend && npm run build
```

**Adding an AI provider:** implement `draft_answer(...)` from [`backend/app/providers/base.py`](backend/app/providers/base.py) in a new module (see `anthropic_provider.py` for the reference, including how each failure mode maps to a typed error), then register it in `factory.py`. The prompt itself is shared in `prompts.py`, so a new provider only owns the transport and structured-output mechanics.

Please keep the invariants: the API key stays server-side, endpoints validate input, and errors map to the clean envelope rather than leaking stack traces.

## License

[MIT](LICENSE) © 2026 Asresh Kuricheti
