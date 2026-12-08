# VectorStream — Multi-tenant RAG Evaluation & Hallucination Audit Platform

VectorStream is a full-stack final-year BTech project that lets isolated workspaces ingest knowledge, retrieve supporting passages, generate grounded answers, and audit answer support. The current stack is **Django REST Framework + React/Vite + PostgreSQL/pgvector + Google Gemini**.

The previous FastAPI API has been migrated to Django. The React app keeps the same `/api/v1` paths and the existing workspace flows, so frontend behaviour such as registration, knowledge-base management, document ingestion, querying, evaluation runs, and audit history is retained.

## 1. Main capabilities

- **Multi-tenant workspaces:** organisation registration, workspace slug, JWT login, workspace-scoped records, and tenant-filtered access.
- **Knowledge bases:** create and manage isolated collections.
- **Document ingestion:** accept text/Markdown, normalize text, create overlapping chunks, and store vectors.
- **Semantic retrieval:** create question embeddings and retrieve the closest chunks using PostgreSQL `pgvector` cosine distance.
- **Grounded answer generation:** call Gemini Interactions API with retrieved evidence and source labels; prompt-injecting instructions in documents are treated as untrusted data.
- **Hallucination audit:** use Gemini as an LLM judge to assess unsupported claims and contradictions. The no-key demo path uses labelled lexical overlap heuristics.
- **Evaluation runs:** run up to 100 test cases and aggregate retrieval hit rate, context relevance, answer groundedness, and estimated hallucination rate.
- **Audit trail:** store question, answer, optional candidate answer, source passages, and evaluation metrics.
- **API documentation:** Django REST Framework OpenAPI schema and Swagger UI.

## 2. Architecture

```mermaid
flowchart TD
    UI[React + Vite dashboard] -->|Bearer JWT| API[Django REST Framework]
    API --> AUTH[JWT authentication + tenant context]
    API --> KB[Knowledge Base API]
    API --> ING[Document ingestion]
    API --> RAG[RAG query service]
    API --> EVAL[Evaluation + audit service]
    AUTH --> DB[(PostgreSQL + pgvector)]
    KB --> DB
    ING --> CH[Chunker]
    CH --> EMB[Gemini Embedding adapter]
    EMB --> DB
    RAG --> RET[Cosine similarity retrieval]
    RET --> DB
    RET --> GEN[Gemini Interactions API answer generation]
    GEN --> JUDGE[Gemini LLM-as-judge]
    JUDGE --> DB
    EVAL --> RAG
```

### Technology stack

| Layer | Technology | Role |
|---|---|---|
| Frontend | React 19, Vite 8 | Workspace dashboard and RAG playground |
| Backend | Django 5.2 LTS, Django REST Framework | API, authentication, business logic |
| Database | PostgreSQL 16 | Tenant, user, document and evaluation records |
| Vector search | pgvector | Store embeddings and cosine-distance retrieval |
| LLM | Gemini API via `google-genai` | Grounded answer generation and LLM judging |
| Embeddings | `gemini-embedding-001`, 768 dimensions | Document and query vector representations |
| Authentication | JWT + Django Argon2 password hashing | Workspace login and API access |
| API docs | drf-spectacular + Swagger UI | Interactive API reference |
| Deployment | Docker Compose, Gunicorn, Nginx | Local container-based stack |

Google's Gemini embedding model supports configurable output dimensions; VectorStream pins vectors to 768 dimensions for the `pgvector` column. The model and provider are recorded per knowledge base to prevent accidental mixing of incompatible vectors. See the official [Gemini embedding announcement](https://developers.googleblog.com/en/gemini-embedding-available-gemini-api/) and [Google Gen AI Python SDK documentation](https://googleapis.github.io/python-genai/).

## 3. Prerequisites

For Docker deployment, install Docker Desktop / Docker Engine and Docker Compose.

For manual development, install:

- Python 3.12+
- Node.js 22+
- PostgreSQL 16 with the `pgvector` extension
- A Gemini API key from [Google AI Studio](https://aistudio.google.com/app/apikey) to activate Gemini features

## 4. Run with Docker (recommended)

1. Open a terminal in the project root (`vectorstream/`).
2. Copy the environment template:

   **Windows PowerShell**

   ```powershell
   Copy-Item .env.example .env
   ```

   **macOS/Linux**

   ```bash
   cp .env.example .env
   ```

3. Edit `.env`. Set a long random `SECRET_KEY` and add your `GEMINI_API_KEY`. Do not commit `.env` to Git.
4. Start the stack:

   ```bash
   docker compose up --build
   ```

5. Open these addresses:

   - React dashboard: http://localhost:8080
   - Django API health: http://localhost:8000/health
   - Swagger API docs: http://localhost:8000/docs
   - OpenAPI schema: http://localhost:8000/api/schema

Django applies migrations on API container startup. PostgreSQL data is stored in the `vectorstream_pgdata` volume.

Stop services:

```bash
docker compose down
```

Remove services and the database volume (this permanently deletes local data):

```bash
docker compose down -v
```

## 5. Run locally without Docker

Create the PostgreSQL database and enable pgvector:

```sql
CREATE DATABASE vectorstream;
\c vectorstream
CREATE EXTENSION IF NOT EXISTS vector;
```

Create and activate a Python virtual environment from `backend/`:

```powershell
# Windows PowerShell
py -3.12 -m venv .venv
.\.venv\Scripts\Activate.ps1
pip install -r requirements-dev.txt
```

```bash
# macOS/Linux
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements-dev.txt
```

Copy `.env.example` to the project root as `.env`, edit the database credentials and Gemini key, then from `backend/` run:

```bash
python manage.py migrate
python manage.py check
python manage.py runserver 0.0.0.0:8000
```

In a second terminal:

```bash
cd frontend
npm install
npm run dev
```

Open http://localhost:5173. The API is http://localhost:8000/api/v1.

## 6. Gemini configuration and fallback behaviour

Set these values in the root `.env` file:

```env
GEMINI_API_KEY=your-google-ai-studio-key
GEMINI_GENERATION_MODEL=gemini-3.8-flash
GEMINI_EMBEDDING_MODEL=gemini-embedding-001
GEMINI_JUDGE_ENABLED=true
VECTOR_DIMENSIONS=768
```

The defaults are configurable. Text generation and LLM-judge requests use the Google Gen AI SDK Interactions API; embeddings use the SDK embedding endpoint. The generation model is isolated in one environment setting so it can be changed without editing application code.

**Important embedding rule:** a knowledge base records its embedding provider and model when it is created. If it was created with the local fallback, it continues using local vectors even after a Gemini key is later added. Create a new knowledge base and re-index its documents to move it to Gemini embeddings. This avoids comparing vectors generated by different embedding models.

When no Gemini key is configured, local hashing embeddings and extractive evidence previews keep the app demonstrable. The UI/API indicate the local mode. These local embeddings are a deterministic lexical baseline, not semantic embeddings.

## 7. First-use walkthrough

1. Register a workspace and admin user.
2. Sign in using the workspace slug, email, and password.
3. Create a knowledge base (for example, `Electronics reference notes`).
4. Paste a source document into the document ingestion form. Use factual content with clear sentences.
5. Open the RAG playground and ask a question answerable from that source.
6. Inspect retrieved evidence and source labels. With Gemini configured, answers are generated from the retrieved context and cite the source IDs.
7. Open Evaluations. Enter a test question and expected answer; optionally paste a candidate answer from another RAG system.
8. Run the evaluation and review retrieval hit rate, context relevance, answer groundedness, unsupported claims, and contradictions.

## 8. API endpoints

All application endpoints are prefixed with `/api/v1`.

| Method | Endpoint | Purpose |
|---|---|---|
| POST | `/auth/register` | Create tenant, workspace admin and JWT |
| POST | `/auth/login` | Sign in with workspace slug, email and password |
| GET | `/auth/me` | Read current authenticated user |
| GET | `/dashboard/summary` | Tenant-scoped dashboard counts |
| GET / POST | `/knowledge-bases` | List or create knowledge bases |
| GET / POST | `/knowledge-bases/{kb_id}/documents` | List or ingest documents |
| POST | `/query` | Retrieve, generate, audit and save an answer |
| GET / POST | `/evaluations` | List or create a multi-case evaluation run |
| GET | `/evaluations/{run_id}` | Read evaluation metrics and audit records |

### Register example

```bash
curl -X POST http://localhost:8000/api/v1/auth/register \
  -H "Content-Type: application/json" \
  -d '{"organization_name":"Acme Labs","full_name":"Alex Morgan","email":"alex@example.com","password":"a-long-demo-password"}'
```

### Create a knowledge base

```bash
curl -X POST http://localhost:8000/api/v1/knowledge-bases \
  -H "Authorization: Bearer YOUR_TOKEN" \
  -H "Content-Type: application/json" \
  -d '{"name":"Product docs","description":"Internal product reference"}'
```

### Ingest text

```bash
curl -X POST http://localhost:8000/api/v1/knowledge-bases/YOUR_KB_ID/documents \
  -H "Authorization: Bearer YOUR_TOKEN" \
  -H "Content-Type: application/json" \
  -d '{"filename":"overview.md","content":"VectorStream stores text chunks in PostgreSQL using pgvector. It creates Gemini embeddings and retrieves evidence by cosine distance."}'
```

### Run an evaluation

```bash
curl -X POST http://localhost:8000/api/v1/evaluations \
  -H "Authorization: Bearer YOUR_TOKEN" \
  -H "Content-Type: application/json" \
  -d '{
    "knowledge_base_id":"YOUR_KB_ID",
    "name":"RAG baseline",
    "top_k":5,
    "cases":[
      {"question":"Where are text chunks stored?","expected_answer":"PostgreSQL using pgvector"},
      {"question":"How does retrieval work?","expected_answer":"Gemini embeddings and cosine distance","candidate_answer":"The system uses cosine distance and a made-up quantum index."}
    ]
  }'
```

Use Swagger UI at `/docs` for the full request and response schema.

## 9. Folder structure

```text
vectorstream/
├── backend/
│   ├── config/
│   │   ├── settings.py            # Django, DRF, PostgreSQL, CORS, Gemini config
│   │   ├── urls.py                # API and Swagger routes
│   │   ├── asgi.py
│   │   └── wsgi.py
│   ├── api/
│   │   ├── migrations/            # PostgreSQL + pgvector schema
│   │   ├── services/
│   │   │   ├── chunking.py        # Overlapping chunk splitter
│   │   │   ├── gemini.py          # Gemini embeddings, generation, LLM judge
│   │   │   ├── retrieval.py       # Tenant-scoped pgvector cosine retrieval
│   │   │   ├── rag.py             # RAG workflow orchestration
│   │   │   └── auditor.py         # Lexical fallback metrics
│   │   ├── tests/                 # Service and API tenant-isolation tests
│   │   ├── models.py              # Tenant, user, KB, document, chunk, audit models
│   │   ├── serializers.py         # DRF validation and response contracts
│   │   ├── authentication.py      # Workspace-aware JWT auth
│   │   ├── tokens.py              # JWT issuance
│   │   └── views.py               # REST API endpoints
│   ├── manage.py
│   ├── requirements.txt
│   ├── requirements-dev.txt
│   ├── pytest.ini
│   └── Dockerfile
├── frontend/
│   ├── src/App.jsx                # Existing React workspace UI
│   ├── src/styles.css
│   ├── package.json
│   ├── vite.config.js
│   ├── Dockerfile
│   └── nginx.conf
├── docs/
│   ├── architecture.md
│   ├── security-and-roadmap.md
│   └── evaluation-methodology.md
├── .env.example
├── docker-compose.yml
└── README.md
```

## 10. Tests

From `backend/` after installing `requirements-dev.txt`:

```bash
pytest -q
```

The suite includes pure service tests (chunk splitting, embedding determinism, lexical audit) and a database-backed integration test proving that one workspace cannot list another workspace's knowledge bases or fetch its documents.

Run Django checks and migrations with:

```bash
python manage.py check
python manage.py makemigrations --check --dry-run
python manage.py migrate --check
```

## 11. Limitations and production hardening

- LLM-as-judge outputs are estimates and can be wrong. Build a human-labelled benchmark to measure precision/recall and calibrate thresholds before claiming a hallucination detection rate.
- The lexical fallback is not semantic and must not be presented as a true semantic embedding model.
- Application-level tenant filtering is implemented on all tenant-owned API reads and writes. For a public SaaS deployment, add PostgreSQL Row-Level Security with a non-owner DB role and cross-tenant direct-SQL tests.
- The browser keeps the access token in `localStorage` to preserve the existing React session flow. For production, move to Secure, HttpOnly, SameSite cookies with CSRF controls and add refresh-token rotation.
- Add file uploads/PDF parsing, async ingestion workers, document versioning, re-indexing, deletion workflows, hybrid BM25 + dense retrieval, reranking, evaluator datasets, run comparison, latency/token/cost measurement, and downloadable audit reports as future modules.
- The Compose credentials are local-development defaults. Replace passwords and secrets before exposing any service publicly.


## Local demo session persistence

Workspace data is persisted in the named Docker volume `vectorstream_pgdata`. The browser stores the signed-in session in `localStorage`. The local demo access-token lifetime defaults to 12 hours (`ACCESS_TOKEN_EXPIRE_MINUTES=720`) so a long classroom session is less likely to be interrupted. When the API rejects an expired token, the frontend clears only that stale browser session and prompts the user to sign in again; it does not delete tenant data or database volumes.

To change the lifetime, set `ACCESS_TOKEN_EXPIRE_MINUTES` in `.env` and recreate the API container. Do not use a long-lived access token as a substitute for refresh-token rotation in a public production deployment.
