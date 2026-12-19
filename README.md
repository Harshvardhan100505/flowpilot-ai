# FlowPilot AI — Enterprise AI Workflow Automation Platform

FlowPilot AI is a full-stack enterprise AI workflow automation platform that converts natural-language business requests into **validated Directed Acyclic Graph (DAG)** workflows, connects external APIs, retrieves grounding context via **FAISS**, executes controlled tool calls, and audits every execution step in **PostgreSQL**.

## Architecture

```text
React + TypeScript + Vite + React Flow + Recharts
                     │  (JWT Bearer, Axios /api)
                     ▼
             FastAPI Backend (Python)
  ┌──────────────────┼──────────────────┐
  │                  │                  │
AI Engine     Workflow Engine     Knowledge Base
- OpenAI API  - DAG Validator     - PDF/TXT Chunker
- NL → JSON   - Safe Templates    - Embeddings
- Tool Calls  - Branch Execution  - FAISS IndexFlatIP
  │                  │                  │
  └──────────────────┼──────────────────┘
                     ▼
     PostgreSQL (pgvector image) + Alembic
     Fernet-Encrypted Secrets & Masked Logs
```

### Core Security & Reliability Guarantees
- **JWT authentication** (`bcrypt` password hashing) and strict **user-level data isolation** on workflows, integrations, knowledge documents, and execution records.
- **No arbitrary shell or raw SQL execution**: the AI tool registry only permits explicit, typed tools (`http_request`, `customer_lookup`, `db_search`, `text_summarize`, `classify_issue`, `send_email`).
- **SSRF protection** on outbound HTTP requests (blocks loopback, link-local, metadata, and private IP ranges by default).
- **LLM outputs treated as untrusted**: AI-generated workflows are strictly validated against Pydantic schema + DAG cycle/reference checks before loading onto the canvas or executing.
- **Secret encryption & redaction**: integration API keys are encrypted at rest with Fernet, never returned to the frontend, and automatically redacted from structured logs and execution payloads.
- **Honest failure & mock labeling**:
  - `POST /api/ai/generate-workflow` returns HTTP `503` when `OPENAI_API_KEY` is not configured (never pretends an LLM ran).
  - External API failures mark the step and execution as `failed` with the real error.
  - Local email delivery uses a clearly labeled **Mock Email Provider** (`delivery_mode: "mock"`, `delivered_externally: false`).
  - Knowledge search uses OpenAI embeddings when configured or an explicitly labeled local deterministic embedding fallback (`local-hash-tfidf-v1`).

## Quick Start with Docker Compose

```bash
cd flowpilot-ai
cp .env.example .env
# Optional: set OPENAI_API_KEY in .env to enable live LLM generation & embeddings
docker compose up --build
```

- **Frontend UI**: http://localhost:3000
- **Backend API & Swagger Docs**: http://localhost:8000/docs
- **Default Demo Login**: `admin@flowpilot.ai` / `FlowPilot!2026`

## Local Development Setup

### Backend
```bash
cd flowpilot-ai/backend
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
export DATABASE_URL=sqlite:///./flowpilot_dev.db   # or your local PostgreSQL DSN
alembic upgrade head
uvicorn app.main:app --reload --port 8000
```

### Frontend
```bash
cd flowpilot-ai/frontend
npm install
npm run dev
```

## Running Tests

### Backend (`pytest`)
```bash
cd flowpilot-ai/backend
pytest -v
```

### Frontend (`vitest` & build)
```bash
cd flowpilot-ai/frontend
npm test
npm run build
```

## Key API Endpoints

| Group | Endpoints |
|---|---|
| Auth | `POST /api/auth/register`, `POST /api/auth/login`, `GET /api/auth/me` |
| Workflows | `GET/POST /api/workflows`, `GET/PUT/DELETE /api/workflows/{id}`, `POST /api/workflows/validate` |
| AI | `POST /api/ai/generate-workflow`, `POST /api/ai/chat`, `POST /api/ai/execute-tool`, `GET /api/ai/tools` |
| Executions | `POST /api/executions/run`, `GET /api/executions`, `GET /api/executions/{id}`, `POST /api/executions/{id}/retry`, `GET /api/executions/{id}/report`, `POST /api/executions/demo/support-webhook` |
| Integrations | `GET/POST /api/integrations`, `POST /api/integrations/{id}/test` |
| Knowledge | `POST /api/knowledge/upload`, `POST /api/knowledge/search`, `GET /api/knowledge/documents`, `DELETE /api/knowledge/documents/{id}` |
| Analytics | `GET /api/analytics/dashboard` |

## Example Demonstration Workflow: AI Customer Support Automation

Seeded automatically on startup:
1. Receive support request via `Support Webhook` (`POST /api/executions/demo/support-webhook`)
2. Extract customer email & issue (`Data Transformation`)
3. Look up customer profile in PostgreSQL (`Database Query: customer_lookup`)
4. Retrieve relevant refund/SLA policies via FAISS (`Database Query: knowledge_search`)
5. Classify priority (`Low` / `Medium` / `High`) and draft reply (`AI Agent`)
6. Branch on `ai_triage.priority == "High"` (`Conditional Branch`)
7. Send urgent escalation or standard reply notification (`Notification` — SMTP or labeled Mock Mode)
8. Save complete execution steps, redacted logs, and live metrics to PostgreSQL and display on the Dashboard.
