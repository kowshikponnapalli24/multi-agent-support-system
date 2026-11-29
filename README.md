# Multi-Agent AI Support System — v2

A customer-support assistant built with FastAPI, LangGraph, Groq, semantic RAG, SQLite, JWT authentication, automated evaluation, and a Streamlit chat UI.

## What's new in v2

- **Persistent conversation memory:** SQLite stores users, conversations, and message history. Follow-up turns receive recent conversation history, and chats survive server restarts.
- **Semantic retrieval verification:** Sentence Transformers creates normalized embeddings; NumPy cosine similarity ranks chunks. The API returns retrieval mode, threshold, best score, and a relevance decision. If the model cannot load, a clearly labelled lexical fallback is used instead of pretending it is semantic.
- **Automated evaluation:** a small golden dataset checks agent routing, expected source retrieval, retrieval mode/score, and non-empty answers. Results are saved to `eval/results.json`.
- **Authentication:** email/password registration, PBKDF2 password hashing, signed JWT bearer tokens, and per-user conversation isolation.
- **Streamlit UI:** login/register, new chats, saved conversation sidebar, chat, source/agent display, and retrieval diagnostics.

## Architecture

Browser/Streamlit → FastAPI → JWT authentication → SQLite conversation history → LangGraph router → retrieval verification → specialized agent → Groq response → SQLite persistence.

## Setup (Windows PowerShell)

Python 3.11–3.13 is recommended for the smoothest ML dependency installation. Python 3.14 may not yet have compatible wheels for every optional ML package.

```powershell
python -m venv venv
.\venv\Scripts\Activate.ps1
python -m pip install --upgrade pip
pip install -r requirements.txt
pip install -r requirements-rag.txt
Copy-Item .env.example .env
```

Edit `.env` and set:

- `GROQ_API_KEY` — your Groq key
- `JWT_SECRET` — a long random secret (32+ characters)
- Optionally `RETRIEVAL_THRESHOLD` — default `0.30`; tune using evaluation results

Do not commit `.env`. The sentence-transformers model downloads on first startup and is cached locally. If it fails to install/load, retrieval switches to a lexical fallback and labels the mode accordingly. For verified semantic retrieval, ensure the response says `sentence_transformers_cosine`.

## Run backend

Terminal 1:

```powershell
uvicorn app.main:app --reload
```

Swagger: http://127.0.0.1:8000/docs

## Run Streamlit frontend

Terminal 2, from project root with the virtual environment active:

```powershell
streamlit run streamlit_app/app.py
```

Default API URL is `http://127.0.0.1:8000/api/v1`. Override with `$env:API_URL` if needed.

## API flow

1. `POST /api/v1/auth/register` with `{ "email": "you@example.com", "password": "at-least-8-chars" }`.
2. `POST /api/v1/auth/login` with the same credentials; copy `access_token`.
3. In Swagger, click **Authorize** and enter `Bearer YOUR_TOKEN` (or just the token depending on the Swagger prompt).
4. Call `POST /api/v1/chat`; reuse the returned `session_id` for follow-up turns.
5. `GET /api/v1/sessions` lists your saved chats; `GET /api/v1/sessions/{session_id}` reads the full conversation.
6. `GET /api/v1/knowledge/search?q=return%20policy` verifies retrieval without generating an answer.

Knowledge ingestion and reindex endpoints now require authentication too.

## Automated evaluation

```powershell
python -m eval.run_evaluation
```

This invokes the configured LLM and writes per-case details and summary metrics to `eval/results.json`. It is a smoke-evaluation harness, not a statistically rigorous benchmark. Add representative, labelled examples from your own policy corpus before reporting scores in a resume or interview.

Run tests:

```powershell
pytest -q
```

## Project structure

```text
app/
  agents/       router and specialist agent nodes
  api/          auth, chat, history, and knowledge endpoints
  graph/        LangGraph workflow
  rag/          embedding retrieval and relevance verification
  auth.py       password hashing and JWT validation
  db.py         SQLite persistence
  config.py     environment configuration
  main.py       FastAPI application
streamlit_app/app.py
  eval/golden_dataset.json
  eval/run_evaluation.py
  tests/test_health.py
  data/knowledge_base/returns.txt
```

## Security and production notes

This is an educational portfolio project. Before production, add HTTPS, rate limiting, email verification/password reset, refresh-token rotation/revocation, stronger secrets management, database migrations, backups, PII retention controls, and admin/role-based permissions for knowledge ingestion. SQLite is appropriate for a local demo; use PostgreSQL for multi-user deployment. Never expose the Groq API key to Streamlit or the browser.

The assistant does not access live order systems, create tickets, issue refunds, or perform real-world escalation actions. It must not claim otherwise.
