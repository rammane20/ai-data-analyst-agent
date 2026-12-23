# 💸 FREE_SETUP.md — running this project with zero budget

This project is designed so that **every layer can run free of charge**. You need
no credit card anywhere. Pick one row from each table and you are live.

---

## 1. The LLM brain

| Option | Cost | Needs internet | Quality for this agent | How to get it |
|---|---|---|---|---|
| `LLM_PROVIDER=mock` (default) | ₹0 | No | Deterministic planner — runs the whole demo + evals out of the box | Nothing, it is the default |
| **Groq** ⭐ recommended | Free tier, no card | Yes | Excellent — Llama 3.3 70B does function calling reliably, and Groq is the fastest inference available | Sign up at **console.groq.com** → *API Keys* → *Create API Key* |
| **Google Gemini** | Free tier, no card | Yes | Very good — Gemini Flash handles tool calls well | Sign up at **aistudio.google.com** → *Get API key* |
| **GitHub Models** | Free with your GitHub account | Yes | Good — good for prototyping; you already have a GitHub account | Create a GitHub **fine-grained PAT** with `models:read` permission |
| **OpenRouter** | Models tagged `:free` are ₹0 | Yes | Varies by model | Sign up at **openrouter.ai** → *Keys* |
| **Ollama** | ₹0 forever, fully local | **No** | Good if you pull a tool-calling model (Llama 3.1 8B+) | Install from **ollama.com**, then `ollama pull llama3.1:8b` |

All of these (except mock) use the **same `openai` provider class** — you only change
three environment variables: `OPENAI_BASE_URL`, `OPENAI_API_KEY`, `OPENAI_MODEL`.

### Copy-paste `.env` presets

```bash
pip install openai          # one shared dependency for every option below
cp .env.example .env
```

**Groq (recommended — fastest, generous free tier):**
```env
LLM_PROVIDER=openai
OPENAI_BASE_URL=https://api.groq.com/openai/v1
OPENAI_API_KEY=gsk_your_free_key_here
OPENAI_MODEL=llama-3.3-70b-versatile
```

**Google Gemini:**
```env
LLM_PROVIDER=openai
OPENAI_BASE_URL=https://generativelanguage.googleapis.com/v1beta/openai/
OPENAI_API_KEY=AIza_your_free_key_here
OPENAI_MODEL=gemini-3.5-flash-lite
```

> ⚠️ **Gemini notes (verified 2026-12-18):** older `2.5` models are retired for
> new API keys — Google itself points new users to `gemini-3.5-flash-lite`.
> Also, Google rejects requests from some networks and most datacenter/VPN IPs
> with *"User location is not supported for the API use"* even when the key is
> valid. If you see that error on your machine, don't fight it: swap the three
> variables above for the Groq preset (works in India and everywhere, no card)
> or GitHub Models. Both take two minutes.

**GitHub Models (you already have GitHub):**
```env
LLM_PROVIDER=openai
OPENAI_BASE_URL=https://models.github.ai/inference
OPENAI_API_KEY=github_pat_your_token_here
OPENAI_MODEL=openai/gpt-4o-mini
```

**OpenRouter (free models):**
```env
LLM_PROVIDER=openai
OPENAI_BASE_URL=https://openrouter.ai/api/v1
OPENAI_API_KEY=sk-or-your_key_here
OPENAI_MODEL=meta-llama/llama-3.3-70b-instruct:free
```

**Ollama (fully offline — no account at all):**
```bash
# install from ollama.com, then:
ollama pull llama3.1:8b
```
```env
LLM_PROVIDER=openai
OPENAI_BASE_URL=http://localhost:11434/v1
OPENAI_API_KEY=ollama
OPENAI_MODEL=llama3.1:8b
```

> Model names above were current when this was written; if a provider renamed a
> model, pick any current **tool-calling / function-calling** capable model from
> that provider's console — the agent loop only needs standard OpenAI function calling.

### Keep your keys safe
- Never commit `.env` — `.gitignore` already blocks it.
- If a key ever leaks into git history, revoke it immediately in the provider console.
- Free-tier rate limits (requests/minute, tokens/day) are plenty for development,
  demos and interviews — this agent makes 3–5 LLM calls per question.

---

## 2. The database

| Option | Cost | What you get |
|---|---|---|
| **Built-in demo database** (default) | ₹0 | Seeded in-memory MongoDB (`mongomock`): 120 products, 220 customers, ~2,500 orders. Nothing to install or sign up. |
| **MongoDB Atlas M0** | Free **forever**, 512 MB, no card | A real cloud cluster, and M0 includes **Atlas Vector Search** — so the hybrid-RAG upgrade story stays free too. |

### Atlas M0 in 6 steps
1. Sign up at **cloud.mongodb.com** (no credit card needed for M0).
2. *Create deployment* → choose the **M0 FREE** tier → region near you (e.g. Mumbai).
3. *Database Access* → create a user + password (remember them).
4. *Network Access* → add your IP (`0.0.0.0/0` for testing from campus/hotels, tighten later).
5. Get the connection string from *Connect → Drivers*, then in `.env`:
   ```env
   MONGODB_URI=mongodb+srv://<user>:<password>@<cluster>.mongodb.net/?retryWrites=true&w=majority
   MONGODB_DB=ai_analyst
   ```
6. Load the demo dataset once (with the backend running):
   ```bash
   curl -X POST http://localhost:8000/api/seed -H "Content-Type: application/json" -d '{"confirm": true}'
   ```

Demo mode and Atlas mode share the same code path — switching is just the URI.

### Free embeddings: MongoDB Model API (Voyage AI by MongoDB) ✅ verified

MongoDB hosts Voyage AI embedding models behind `https://ai.mongodb.com/v1/embeddings`
at no cost — this is the embedding layer for the planned **Atlas Vector Search /
hybrid-RAG upgrade**, with no separate Voyage AI account.

1. In Atlas (or the MongoDB console): **Model API → Create Model API Key** → copy it
   (keys start with `al-`).
2. Put it in `.env`:
   ```env
   MONGODB_MODEL_API_KEY=al_your_key_here
   MONGODB_MODEL_ENDPOINT=https://ai.mongodb.com/v1
   VOYAGE_MODEL=voyage-3.5-lite
   ```
3. Use it in code (module: `app/db/embeddings.py`, already wired and unit-tested):
   ```python
   from app.config import get_settings
   from app.db.embeddings import VoyageEmbedder

   vectors = VoyageEmbedder(get_settings()).embed(["total revenue by year"])
   ```
   Use `input_type="query"` when embedding search queries vs. `input_type="document"`
   for corpus text — Voyage models are trained to tell the two apart.

Smoke-test the real endpoint any time (network call, needs the key):

```bash
RUN_LIVE_EMBEDDING=1 python -m pytest tests/test_embeddings.py -k live -v
```

---

## 3. Hosting the demo (for your resume link)

| Layer | Free host | Notes |
|---|---|---|
| Streamlit frontend | **Streamlit Community Cloud** | Free, connects straight to your GitHub repo |
| FastAPI backend | **Render** free tier, or **Hugging Face Spaces** (Docker) | Render free services sleep after inactivity; first request is slow |
| Database | Atlas M0 (above) | Also reachable from the hosted services — add their IPs or `0.0.0.0/0` |

A deployed link on your resume ("try it live") converts far more recruiters than a
repo alone — and this whole stack costs nothing monthly.

---

## 4. What this means in practice

```bash
# Absolute minimum: zero keys, zero installs beyond requirements, offline:
python -m pytest tests/ -v          # 33 tests pass with the mock planner
uvicorn app.main:app --reload --port 8000
streamlit run frontend/streamlit_app.py

# First step up (5 minutes, one free signup):
#   Groq key -> .env -> restart uvicorn -> the same UI now answers with a real LLM
```

The deliberate design point for interviews: the agent, guard, tools and eval harness
are **provider-agnostic**. Swapping the brain costs three environment variables —
which is exactly the abstraction a production team wants.
