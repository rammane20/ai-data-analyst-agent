# AI Data Analyst Agent

Ask plain-English questions about an e-commerce MongoDB database. An LLM agent reads the schema, writes a MongoDB aggregation pipeline as JSON, validates it through a strict read-only security guard (including nested pipelines), runs it with a read-only database user and timeout (`maxTimeMS`), retries **once** on failure, and returns the **answer, table, chart, and exact validated pipeline used**.

Author: **Suyash Mauli Mane** · suyashmane97@gmail.com

---

## Architecture

```text
Streamlit Chat UI (frontend/streamlit_app.py)
        │  POST /api/query
        ▼
FastAPI Backend (app/main.py, app/api/routes.py)
  - Structured logging + secret-masked URI logs
  - HTTP 503 on DatabaseUnavailableError
        │
        ▼
Agent Orchestrator (app/agent/orchestrator.py)
  1. List & inspect allowed collections (customers, products, orders)
  2. Call LLM provider (Gemini / Ollama / mock) -> JSON tool call
  3. Surface JSON parse errors cleanly (never silently drop them)
  4. Validate pipeline via Pipeline Guard (app/validation/pipeline_guard.py)
     - Stage allowlist only
     - Block $out, $merge, $where, $function, $accumulator (top-level + nested)
     - Allow $lookup / $unionWith ONLY for allowlisted collections
     - Recursively validate nested pipelines ($lookup, $unionWith, $facet)
     - Positive integer $limit injected/clamped + regex/depth/payload caps
  5. Execute on MongoDB as read-only user (`read` role) with maxTimeMS
  6. On error -> feed error + hint back to LLM and retry ONCE
  7. Return: answer, table, chart spec, pipeline_used, collection_used, steps
```

---

## Security Controls (The LLM Is Untrusted)

| Layer | Implementation | Protection |
|---|---|---|
| **Least-privilege DB user** | `docker/mongo-init.js` + `MONGODB_URI` | App user has **only** the `read` role; MongoDB rejects writes even if code is bypassed. |
| **Separate seed user** | `MONGODB_SEED_URI` in `app/db/seed.py` | Only the manual seed CLI has write access; the API never receives write credentials. |
| **Stage allowlist** | `ALLOWED_STAGES` in `pipeline_guard.py` | Only approved read-only stages pass; unknown stages are rejected automatically. |
| **Recursive nested validation** | `_validate_stages()` | Catches `$out`, `$merge`, `$where`, `$function`, `$accumulator` inside `$lookup`, `$unionWith`, `$facet`, and `$expr`. |
| **Join collection allowlist** | `validate_collection()` + `$lookup`/`$unionWith` check | Joins/unions work only on `ALLOWED_COLLECTIONS` (`customers`, `products`, `orders`). |
| **Resource limits** | `$limit` injection + `maxTimeMS` + `MAX_NESTING_DEPTH=3` | Caps returned rows (`MAX_RESULT_DOCS=100`), query runtime (`MAX_TIME_MS=5000`), and recursion depth. |
| **Retry cap** | `MAX_RETRIES=1` in `orchestrator.py` | Prevents infinite loops and protects API quota / database load. |
| **Secret hygiene** | `.env` in `.gitignore` + `mask_uri()` | Credentials stay out of Git and out of log messages. |

---

## Setup Guide (Windows PowerShell)

### 1. Python virtual environment & dependencies
Developed/checked with **Python 3.12.10** (Python 3.11+ also supported):

```powershell
python -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install --upgrade pip
pip install -r requirements.txt

# Pin exact versions installed in your environment:
pip freeze > requirements.lock.txt
```

Official package pages: [FastAPI](https://pypi.org/project/fastapi/) · [Pydantic](https://pypi.org/project/pydantic/) · [PyMongo](https://pypi.org/project/pymongo/) · [Streamlit](https://pypi.org/project/streamlit/) · [Plotly](https://pypi.org/project/plotly/) · [pytest](https://pypi.org/project/pytest/) · [openai](https://pypi.org/project/openai/)

### 2. Configure `.env`
```powershell
Copy-Item .env.example .env
git check-ignore -v .env   # Must print .gitignore:...:.env
```
Edit `.env` to replace `CHANGE_ME_*` passwords and choose your LLM preset:

- **Google Gemini** (check current model names at https://ai.google.dev/gemini-api/docs/openai):
  ```env
  LLM_PROVIDER=openai
  OPENAI_BASE_URL=https://generativelanguage.googleapis.com/v1beta/openai/
  OPENAI_API_KEY=your_gemini_api_key
  OPENAI_MODEL=gemini-3.5-flash-lite
  ```
- **Ollama (local, offline)** (check models at https://ollama.com/library):
  ```env
  LLM_PROVIDER=openai
  OPENAI_BASE_URL=http://localhost:11434/v1
  OPENAI_API_KEY=ollama
  OPENAI_MODEL=llama3.1:8b
  ```
- **Offline code-check mode:** `LLM_PROVIDER=mock` (tests wiring only, **not** accuracy).

*(For live Gemini/Ollama calls, also install `pip install openai`.)*

### 3. Start MongoDB with Docker authentication
Install [Docker Desktop](https://www.docker.com/products/docker-desktop/), start it, then:

```powershell
docker compose up -d
docker compose ps          # Wait for status: (healthy)
docker compose logs mongodb | Select-String "Created read-only user"
```

Verify the read-only user cannot write (replace `YOUR_RO_PASS`):
```powershell
docker exec -it ai_analyst_mongo mongosh "mongodb://analyst_ro:YOUR_RO_PASS@127.0.0.1:27017/ai_analyst?authSource=ai_analyst" --eval "db.orders.insertOne({hack: true})"
# Expected: MongoServerError: not authorized on ai_analyst ...
```

### 4. Seed sample data (fixed random seed `42`)
Preview first (no DB required):
```powershell
python -m app.db.seed --dry-run
# Deterministic output: 120 products, 220 customers, 3,553 orders (2024-2026)
```
Write to Docker MongoDB using `MONGODB_SEED_URI`:
```powershell
python -m app.db.seed --seed 42
```

### 5. Run the Backend & Streamlit UI
Terminal 1 (FastAPI):
```powershell
uvicorn app.main:app --reload --port 8000
```
Terminal 2 (Streamlit):
```powershell
streamlit run frontend/streamlit_app.py
```
Open **http://localhost:8501** (API docs: **http://localhost:8000/docs**).

---

## API Endpoints

| Endpoint | Method | Purpose |
|---|---|---|
| `/api/health` | `GET` | App status, DB mode, LLM provider (returns HTTP `503` if DB is down) |
| `/api/schema` | `GET` | Allowlisted collections + inferred field summary |
| `/api/query` | `POST` | Runs the agent loop; returns `answer`, `table`, `chart`, `pipeline_used`, `collection_used`, `steps`, `retries`, `malformed_blocked` |
| `/api/seed` | `POST` | Seeds writable/demo DBs (`{"confirm": true}`); returns HTTP `403` on read-only DB users |

---

## Tests & 30-Question Real-LLM Evaluation

```powershell
# Run full test suite (pipeline guard, nested attacks, bad JSON, retry-once, empty results, DB down, API)
python -m pytest tests/ -v

# Run 30-question ground-truth eval on your REAL LLM (Gemini or Ollama)
python -m evals.run_eval --limit 5 --stdout   # Quick smoke test
python -m evals.run_eval --stdout             # Full 30 questions -> saves evals/report.md & evals/results.json
```

> **Honest reporting:** Accuracy metrics must come from running `evals/run_eval.py` against a real LLM (`openai` with Gemini or Ollama). `--provider mock` only verifies code flow.

---

## Live Demo (Railway)

- **Streamlit UI (Monochrome Edition):** https://ui-production-fca76b05.up.railway.app
- **FastAPI Backend:** https://api-production-18056de9.up.railway.app
- **Interactive API Docs:** https://api-production-18056de9.up.railway.app/docs

## Screenshots

### Hero, Fixed Navbar, Live KPIs & 4-Stage Pipeline
![AI Data Analyst Hero & Pipeline](docs/screenshots/linkedin_1_hero.png)

### Security Architecture, Visual Showcase & Quick Prompts
![Security & Visual Showcase](docs/screenshots/linkedin_2_showcase.png)

### Live MongoDB Query, Monochrome Chart & Tabular Output
![Live Query Result](docs/screenshots/linkedin_3_live_query.png)

---

## Folder Structure

```text
ai-data-analyst-agent/
├── docker/mongo-init.js       # Creates read-only app user on first boot
├── docker-compose.yml         # MongoDB 7.0 with auth, bound to 127.0.0.1
├── .env.example               # Safe env template (no real secrets)
├── .gitignore                 # Blocks .env, .venv, caches, eval raw JSON
├── requirements.txt           # Core dependencies (pin with pip freeze)
├── app/
│   ├── config.py              # Validated env settings
│   ├── logging_setup.py       # Shared logging + mask_uri()
│   ├── main.py                # FastAPI app, CORS, 503 handler
│   ├── api/                   # Pydantic models + routes
│   ├── db/                    # Read-only MongoBackend, DemoBackend, seed CLI
│   ├── validation/            # Recursive read-only pipeline guard
│   ├── tools/                 # Tool specs + executors (with maxTimeMS)
│   ├── agent/                 # Provider layer, schema helpers, orchestrator
│   └── utils/                 # BSON/JSON serialization + INR formatting
├── frontend/streamlit_app.py  # Chat UI + table + chart + pipeline viewer
├── evals/
│   ├── questions.json         # 30 ground-truth questions (seed=42)
│   ├── run_eval.py            # Real-LLM eval runner
│   └── report.md              # Generated from your actual eval run
└── tests/                     # Guard, nested attacks, failure modes, API tests
```

---

## Limitations

1. **No API authentication yet:** FastAPI endpoints (`/api/query`, `/api/schema`, `/api/seed`) have no user login or rate limiting — add auth before exposing publicly.
2. **Short-pattern ReDoS:** `$regex` length is capped at `200` characters, but catastrophic backtracking is still possible with short pathological regexes (MongoDB `maxTimeMS` acts as the backstop).
3. **One tool call per turn:** `OpenAILLM` and `AnthropicLLM` execute only the first tool call emitted per turn to keep conversation history consistent.
4. **In-memory test parity:** `mongomock` does not enforce real MongoDB `maxTimeMS` timeouts or every aggregation edge case — always verify live queries against Docker MongoDB.
5. **Fixed sample schema:** Prompts and `evals/questions.json` target the 3 seeded collections (`customers`, `products`, `orders`, `seed=42`).
6. **External provider availability:** Google Gemini free tier may return location errors on some networks/VPNs; Ollama requires sufficient local RAM and a downloaded tool-calling model.
7. **Evaluation metrics:** Accuracy numbers are only meaningful after running `python -m evals.run_eval` against your real LLM — `mock` does not measure model accuracy.

---

## License

MIT © 2026 Suyash Mauli Mane
