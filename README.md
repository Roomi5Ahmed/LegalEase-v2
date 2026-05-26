# LegalEase v2.0 — AI-Powered Contract Intelligence

Analyze legal documents with AI: detect unfair clauses, calculate fairness scores, generate redlined counter-proposals, and get jurisdiction-aware compliance validation — all in a dark-themed, responsive web app.

![Stack](https://img.shields.io/badge/Python-FastAPI-009688?logo=python&logoColor=white)
![Stack](https://img.shields.io/badge/Next.js_15-000000?logo=next.js&logoColor=white)
![Stack](https://img.shields.io/badge/PostgreSQL-4169E1?logo=postgresql&logoColor=white)
![Stack](https://img.shields.io/badge/ChromaDB-F5A623?logo=chromadb&logoColor=white)
![Stack](https://img.shields.io/badge/Mistral_AI-FF6600?logo=mistral&logoColor=white)

---

## Features

| Feature | Description |
|---|---|
| **Clause Detection** | LLM-powered analysis identifies hidden fees, auto-renewal traps, data-selling clauses, arbitration waivers, non-competes, and 10+ other flag types |
| **Fairness Scoring** | Weighted severity + density penalty → A–F grade with numeric score |
| **Financial Exposure** | Extracts structured cost data from flagged clauses: amounts, currencies, trigger conditions, worst-case totals |
| **Jurisdiction Validation** | Checks clauses against 6 legal frameworks including CCPA, GDPR, DPDP Act 2023, NYC Rent Stabilization, and more |
| **Redlining** | SSE-streamed AI counter-clause generation with side-by-side diff view |
| **RAG Chat** | Semantic search over your document using ChromaDB + sentence-transformers for instant Q&A |
| **PDF Export** | ReportLab-generated redlined document with Unicode font support |
| **No Auth Required** | Anonymous sessions via UUID in localStorage — upload and analyze instantly |

### Supported Jurisdictions

California · New York · European Union · United Kingdom · Delhi NCR (India) · Federal USA

### Supported Document Types

Apartment Lease · Employment Contract · SaaS / Software ToS · Freelance Agreement · General

---

## Tech Stack

**Frontend** — Next.js 15 (App Router) · React 19 · TypeScript · Tailwind CSS 3.4 · Linear-style dark design

**Backend** — Python 3.12 · FastAPI · SQLAlchemy (async) · PostgreSQL 16 · ReportLab

**AI** — Mistral AI `mistral-large-latest` (direct httpx streaming) · `sentence-transformers` (all-MiniLM-L6-v2) · ChromaDB 0.5.23

---

## Quick Start (Local Development)

### Prerequisites

- Python 3.12+
- Node.js 20+
- Docker (for PostgreSQL + ChromaDB)
- Mistral AI API key ([get one free](https://console.mistral.ai))

### 1. Clone and set up backend

```bash
git clone https://github.com/your-org/legalease-v2
cd legalease-v2/backend

python -m venv .venv
.venv\Scripts\activate    # Windows
source .venv/bin/activate # Mac/Linux

pip install -r requirements.txt

# Add your API key
echo "MISTRAL_API_KEY=your_key_here" > .env
```

### 2. Start infrastructure

```bash
cd ..
docker compose up -d postgres chromadb
```

### 3. Start backend

```bash
cd backend
.venv\Scripts\python -m uvicorn app.main:app --reload --port 8000
```

### 4. Start frontend

```bash
cd frontend
npm install
npm run dev
```

Open http://localhost:3000

### Verify it works

```bash
# Health check
curl http://localhost:8000/api/v1/jurisdictions

# Test LLM
python -c "
from app.services.llm_client import llm_client
import asyncio
print(asyncio.run(llm_client.generate('Say OK', 'Reply with just OK')))
"

# Test ChromaDB
python -c "
import chromadb
print(chromadb.HttpClient(host='localhost', port=8001).heartbeat())
"
```

---

## Project Structure

```
backend/
├── app/
│   ├── api/v1/           # REST routes + WebSocket chat
│   │   ├── routes.py     # Upload, audit, export, feedback endpoints
│   │   └── __init__.py   # WebSocket chat endpoint with RAG
│   ├── data/
│   │   └── jurisdictions.py  # 6 jurisdiction definitions + 5 document types
│   ├── models/
│   │   └── domain.py     # SQLAlchemy models (DocumentSession, ClauseFlag, CostItem, etc.)
│   ├── services/
│   │   ├── llm_client.py        # Mistral AI httpx client (generate + stream)
│   │   ├── audit_engine.py      # Clause detection LLM prompt
│   │   ├── audit_processor.py   # Background audit orchestrator
│   │   ├── fairness_scorer.py   # Weighted severity + density → A–F grade
│   │   ├── cost_extractor.py    # Structured financial data from flagged clauses
│   │   ├── jurisdiction_validator.py  # Rule-based unenforceability checker
│   │   ├── counter_clause.py    # AI counter-proposal generation (SSE)
│   │   ├── rag_service.py      # ChromaDB + sentence-transformers indexing/query
│   │   ├── export_service.py   # ReportLab PDF with Unicode font support
│   │   └── ingestion.py        # PDF/DOCX/TXT text extraction
│   ├── config.py         # Pydantic settings (DB, Chroma, models, limits)
│   ├── database.py       # Async SQLAlchemy engine + session factory
│   ├── errors.py         # Structured error types
│   └── main.py           # FastAPI app entry, CORS, lifespan
├── requirements.txt
├── Dockerfile
└── .env                  # MISTRAL_API_KEY

frontend/
├── app/
│   ├── page.tsx                 # Landing/upload page (dark Linear design)
│   ├── audit/[sessionId]/
│   │   ├── page.tsx             # Audit results (score, flags, costs)
│   │   ├── redline/page.tsx     # Redline editor with SSE streaming diff
│   │   └── chat/page.tsx        # RAG chat interface
│   └── layout.tsx               # Root layout with Inter font
├── components/
│   ├── JurisdictionSelector.tsx
│   ├── DocumentTypeSelector.tsx
│   └── ChatInterface.tsx        # Streaming chat with immutable state
├── lib/
│   └── api.ts           # API client (upload, audit, export, accept-flag, etc.)
├── package.json
├── next.config.js
├── tailwind.config.ts
└── .env.local           # NEXT_PUBLIC_API_URL, NEXT_PUBLIC_WS_URL

fly.toml                 # Fly.io deployment config
docker-compose.yml       # PostgreSQL 16 + ChromaDB 0.5.23 + backend
```

---

## API Endpoints

| Method | Path | Description |
|---|---|---|
| `POST` | `/api/v1/upload` | Upload document for audit (multipart) |
| `GET` | `/api/v1/audit/{id}/status` | Poll audit progress |
| `GET` | `/api/v1/audit/{id}` | Get full audit results (flags, costs, score) |
| `POST` | `/api/v1/audit/{id}/counter-clause` | SSE-stream counter-clause generation |
| `POST` | `/api/v1/audit/{id}/flags/{flag_id}/accept` | Accept a counter-clause for export |
| `POST` | `/api/v1/export/{id}/redline` | Download redlined PDF |
| `GET` | `/api/v1/jurisdictions` | List supported jurisdictions |
| `GET` | `/api/v1/document-types` | List supported document types |
| `POST` | `/api/v1/feedback/flag` | Submit flag feedback |
| `WS` | `/ws/chat/{session_id}` | RAG-augmented document Q&A |

All endpoints (except jurisdictions/document-types) require `X-Session-Token` header (auto-managed by frontend).

---

## Architecture

```
User Browser (Next.js 15)
      │
      ├── HTTP REST ───► FastAPI ──► PostgreSQL
      │                              └── ClauseFlags, CostItems, Sessions
      │
      ├── SSE Stream ──► Mistral AI (counter-clause generation)
      │
      └── WebSocket ───► FastAPI ──► ChromaDB (RAG)
                                     └── sentence-transformers embeddings
```

---

## License

MIT
