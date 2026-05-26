# LegalEase v2.0 — Architecture Graph

## System Overview

```
┌─────────────────────────────────────────────────────────────────────────┐
│                            USER BROWSER                                  │
│  ┌───────────────────────────────────────────────────────────────────┐  │
│  │                      Next.js Frontend (Port 3000)                  │  │
│  │                                                                     │  │
│  │  ─────────────┐  ┌──────────────┐  ┌──────────────────────────┐  │  │
│  │  │ Upload Page │→ │ Audit Results│→ │ Redline Editor / Chat    │  │  │
│  │  │             │  │              │  │                          │  │  │
│  │  │ • Doc Type  │  │ • Score      │  │ • Diff View              │  │  │
│  │  │ • Jurisd.   │  │ • Flags      │  │ • SSE Streaming          │  │  │
│  │  │ • File      │  │ • Costs      │  │ • WebSocket              │  │  │
│  │  └─────────────┘  └──────────────  └──────────────────────────  │  │
│  └───────────────────────────────────────────────────────────────────┘  │
└──────────────────────────┬──────────────────────────────────────────────┘
                           │ HTTP / WebSocket
┌──────────────────────────▼──────────────────────────────────────────────┐
│                        FastAPI Backend (Port 8000)                       │
│                                                                           │
│  ┌───────────────────────────────────────────────────────────────────┐  │
│  │                      API Layer (routes.py)                         │  │
│  │  POST /upload  │  GET /audit/{id}  │  POST /counter-clause       │  │
│  │  GET /status   │  POST /export     │  WS /ws/chat/{id}           │  │
│  └───────────────────────────────────────────────────────────────────┘  │
│                              │                                            │
│  ┌───────────────────────────▼───────────────────────────────────────┐  │
│  │                      Service Layer                                  │  │
│  │                                                                     │  │
│  │  ┌──────────────┐  ┌──────────────┐  ┌──────────────┐            │  │
│  │  │  Ingestion   │  │ Audit Engine │  │ LLM Client   │            │  │
│  │  │  (PDF/DOCX)  │  │ (Gemini)     │  │ (Lazy Init)  │            │  │
│  │  └──────────────  └──────────────┘  └──────────────┘            │  │
│  │                                                                     │  │
│  │  ┌──────────────┐  ┌──────────────  ┌──────────────┐            │  │
│  │  │ Fairness     │  │ Cost         │  │ Jurisdiction │            │  │
│  │  │ Scorer       │  │ Extractor    │  │ Validator    │            │  │
│  │  └──────────────┘  └──────────────┘  └──────────────            │  │
│  │                                                                     │  │
│  │  ┌──────────────  ┌──────────────┐  ┌──────────────┐            │  │
│  │  │ Counter      │  │ RAG Service  │  │ Export       │            │  │
│  │  │ Clause (SSE) │  │ (ChromaDB)   │  │ (ReportLab)  │            │  │
│  │  └──────────────┘  └──────────────  └──────────────┘            │  │
│  └───────────────────────────────────────────────────────────────────┘  │
│                              │                                            │
│  ┌───────────────────────────▼───────────────────────────────────────┐  │
│  │                      Data Layer                                     │  │
│  │                                                                     │  │
│  │  ┌──────────────┐  ┌──────────────┐  ┌──────────────┐            │  │
│  │  │ PostgreSQL   │  │ ChromaDB     │  │ File System  │            │  │
│  │  │ (Sessions,   │  │ (Embeddings, │  │ (Uploads)    │            │  │
│  │  │  Flags,      │  │  Vectors)    │  │              │            │  │
│  │  │  Costs)      │  │              │  │              │            │  │
│  │  └──────────────┘  └──────────────┘  └──────────────┘            │  │
│  └───────────────────────────────────────────────────────────────────┘  │
└─────────────────────────────────────────────────────────────────────────┘
```

## Backend Module Dependency Graph

```
app/
├── main.py ─────────────────────────────────────────────────────────┐
│   │                                                                │
│   ├── config.py (Settings)                                         │
│   ├── database.py (AsyncSession)                                   │
│   ├── errors.py (ErrorCode, AppError)                              │
│   │                                                                │
│   ├── api/v1/                                                      │
│   │   ├── routes.py ─→ services/*                                 │
│   │   │   │                                                        │
│   │   │   ├── ingestion.py (pypdf, pdfplumber, python-docx)       │
│   │   │   ├── audit_engine.py ─→ llm_client.py                   │
│   │   │   ├── fairness_scorer.py                                   │
│   │   │   ├── cost_extractor.py ──→ llm_client.py                 │
│   │   │   ├── jurisdiction_validator.py ──→ data/jurisdictions.py │
│   │   │   ├── counter_clause.py ─→ llm_client.py                 │
│   │   │   ├── rag_service.py (chromadb, sentence-transformers)    │
│   │   │   ├── export_service.py (reportlab)                        │
│   │   │   └── audit_processor.py (orchestrator)                    │
│   │   │                                                            │
│   │   └── __init__.py (WebSocket /ws/chat) ──→ rag_service.py     │
│   │                                                                │
│   ├── models/                                                      │
│   │   ├── domain.py (SQLAlchemy: Session, Flag, Cost, Log, etc.)  │
│   │   └── schemas.py (Pydantic: Request/Response models)           │
│   │                                                                │
│   └── data/                                                        │
│       └── jurisdictions.py (Static registry: 6 regions)            │
```

## Frontend Component Tree

```
app/
├── layout.tsx (Root layout + globals.css)
│
├── page.tsx (Upload Page)
│   ├── JurisdictionSelector.tsx
│   ├── DocumentTypeSelector.tsx
│   └── File Upload Area
│
── audit/[sessionId]/
    ├── page.tsx (Audit Results)
    │   ├── FairnessScoreBadge.tsx
    │   ├── CostImpactCard.tsx
    │   └── ClauseFlagCard.tsx (× N flags)
    │
    ├── processing/page.tsx (Progress Screen)
    │   └── 4-Stage Progress Indicator
    │
    ├── failed/page.tsx (Error Screen)
    │
    ├── redline/page.tsx (Redline Editor)
    │   ├── RedlineDiffView.tsx (× N clauses)
    │   └── Export PDF Button
    │
    └── chat/page.tsx (RAG Chat)
        └── ChatInterface.tsx
            ├── Quick Prompt Buttons
            ├── Message List
            └── Input Form
```

## Data Flow: Upload → Audit

```
1. User uploads file
   │
   ▼
2. POST /api/v1/upload
   │  ├─ Validate file (size, type)
   │  ├─ Extract text (pypdf/pdfplumber/docx)
   │  ├─ Create DocumentSession (status: "processing")
   │  └─ Return session_id
   │
   ▼
3. Background: process_audit(session_id)
   │
   ├── 3a. run_audit() ──→ Gemini 2.0 Flash
   │     └─ Returns: flags[] (clause_text, severity, plain_english)
   │
   ├── 3b. check_jurisdiction_void() ──→ Static rule registry
   │     └─ Tags unenforceable clauses
   │
   ├── 3c. calculate_fairness_score()
   │     └─ Returns: score (0-100), grade (A-F)
   │
   ├── 3d. extract_costs() ──→ Gemini (JSON mode)
   │     └─ Returns: cost_items[] (penalty_type, amount, multiplier)
   │
   ├── 3e. Update DocumentSession (status: "complete")
   │
   └── 3f. rag_service.index_document()
         └─ Chunk → Embed (sentence-transformers) → Store (ChromaDB)
   │
   ▼
4. Frontend polls GET /audit/{id}/status
   │  └─ When "complete" → fetch full results
   │
   ▼
5. Render Audit Results Page
```

## API Endpoint Map

```
┌────────────────────────────────────────────────────────────────────┐
│                      REST Endpoints                                 │
├────────────────┬───────────────────────────────────────────────────┤
│ POST /upload   │ Upload document → returns session_id              │
│ GET /audit/{id}/status │ Poll audit progress                       │
│ GET /audit/{id}      │ Full audit results (flags, score, costs)    │
│ POST /audit/{id}/counter-clause │ SSE stream → counter-clause     │
│ POST /export/{id}/redline │ Download redlined PDF                 │
│ GET /jurisdictions │ List 6 supported jurisdictions               │
│ GET /document-types  │ List 5 document types + quick prompts      │
│ POST /feedback/flag    │ Submit 1-5 rating on flag helpfulness     │
├────────────────┴───────────────────────────────────────────────────┤
│                      WebSocket                                      │
├────────────────┬───────────────────────────────────────────────────┤
│ WS /ws/chat/{id} │ Bidirectional chat with RAG context            │
│                  │ Client → {question}                             │
│                  │ Server → {type: "chunk", content: "..."}        │
│                  │ Server → {type: "done", sources: [...]}         │
└────────────────┴───────────────────────────────────────────────────┘
```

## Database Schema

```
┌─────────────────────────────────────────────────────────────────┐
│                     PostgreSQL                                    │
─────────────────────────────────────────────────────────────────┤
│ document_sessions                                                 │
│ ├── id (UUID, PK)                                                │
│ ├── session_token (String, indexed)                              │
│ ├── document_type (String)                                       │
│ ├── jurisdiction (String)                                        │
│ ├── document_name (String)                                       │
│ ├── raw_text (Text)                                              │
│ ├── fairness_score (Integer)                                     │
│ ├── fairness_grade (String)                                      │
│ ├── status (String: processing|complete|failed)                  │
│ ├── created_at (DateTime)                                        │
│ └── purged_at (DateTime, nullable)                               │
│                                                                   │
│ clause_flags                                                      │
│ ├── id (UUID, PK)                                                │
│ ├── session_id (FK → document_sessions)                          │
│ ├── clause_text (Text)                                           │
│ ├── clause_ref (String)                                          │
│ ├── flag_type (String)                                           │
│ ├── severity (String: critical|high|medium|low)                  │
│ ├── plain_english (Text)                                         │
│ ├── jurisdiction_void (Boolean)                                  │
│ ├── counter_clause (Text, nullable)                              │
│ ── user_accepted (Boolean)                                      │
│                                                                   │
│ cost_items                                                        │
│ ├── id (UUID, PK)                                                │
│ ├── session_id (FK → document_sessions)                          │
│ ├── flag_id (FK → clause_flags)                                  │
│ ├── penalty_type (String)                                        │
│ ├── amount (Float)                                               │
│ ├── currency (String)                                            │
│ ├── trigger_condition (Text)                                     │
│ ── worst_case_multiplier (Float)                                │
│                                                                   │
│ audit_logs                                                        │
│ ├── id (UUID, PK)                                                │
│ ├── session_id (FK → document_sessions, nullable)                │
│ ├── event_type (String)                                          │
│ ├── timestamp (DateTime)                                         │
│ └── event_data (JSON)                                            │
│                                                                   │
│ flag_feedback                                                     │
│ ├── id (UUID, PK)                                                │
│ ├── flag_id (FK → clause_flags)                                  │
│ ├── session_id (FK → document_sessions)                          │
│ ├── rating (Integer: 1-5)                                        │
│ ├── comment (Text, nullable)                                     │
│ └── created_at (DateTime)                                        │
│                                                                   │
│ rate_limits                                                       │
│ ├── session_token (String, PK)                                   │
│ ├── audit_count_today (Integer)                                  │
│ └── last_reset (Date)                                            │
└─────────────────────────────────────────────────────────────────┘

┌─────────────────────────────────────────────────────────────────┐
│                      ChromaDB                                     │
├─────────────────────────────────────────────────────────────────┤
│ Collections: session_{uuid} (one per document session)           │
│ ├── Documents: text chunks (~512 tokens, 50 overlap)             │
│ ├── Embeddings: sentence-transformers (all-MiniLM-L6-v2)        │
│ ├── Metadata: {index, session_id}                                │
│ ── Distance: cosine                                             │
└─────────────────────────────────────────────────────────────────┘
```

## Service Communication Graph

```
                    ┌──────────────┐
                    │   Frontend   │
                    └──────┬───────┘
                           │
              ┌────────────┼────────────┐
              │            │            │
              ▼            ▼            ▼
        ┌──────────┐ ┌────────── ┌──────────┐
        │  REST    │ │   SSE    │ │WebSocket │
        │  HTTP    │ │  Stream  │ │   WS     │
        └────┬─────┘ └────┬─────┘ └────┬─────┘
             │            │            │
             └────────────────────────┘
                          ▼
                   ┌──────────────┐
                   │  FastAPI     │
                   │  Router      │
                   └──────┬───────┘
                          │
          ┌───────────────┼───────────────┐
          │               │               │
          ▼               ▼               ▼
    ┌──────────┐   ┌──────────┐   ┌──────────┐
    │ Ingestion│   │  Audit   │   │   RAG    │
    │ Service  │   │  Engine  │   │  Service │
    └────┬─────   └────┬─────┘   └────┬─────┘
         │              │              │
         │              ▼              │
         │       ┌──────────┐          │
         │       │   LLM    │          │
         │       │  Client  │          │
         │       └────┬─────┘          │
         │            │                │
         │            ▼                │
         │    ┌──────────────┐         │
         │    │ Gemini 2.0   │         │
         │    │ Flash API    │         │
         │    └──────────────┘         │
         │                             │
         ▼                             ▼
    ┌──────────┐               ┌──────────┐
    │PostgreSQL│               │ ChromaDB │
    └──────────┘               └──────────┘
```

## Key Design Decisions

| Decision | Choice | Rationale |
|----------|--------|-----------|
| LLM Provider | Gemini 2.0 Flash | Free tier, 1M context, fast |
| Embeddings | sentence-transformers (local) | No API key needed, free |
| Vector DB | ChromaDB (Docker) | Self-hosted, no cost |
| Streaming | SSE for counter-clause, WS for chat | SSE = one-way, WS = bidirectional |
| Session Auth | UUID in localStorage | No cookies = no GDPR banner |
| File Parsing | pypdf → pdfplumber fallback | Handles most PDFs gracefully |
| Background Tasks | FastAPI BackgroundTasks | Simple, no Celery dependency |
| Lazy Init | Services init on first use | Fast startup, no crash on missing deps |
