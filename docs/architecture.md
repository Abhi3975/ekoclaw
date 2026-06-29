# eko_claw — System Architecture

## Overview

`eko_claw` is a production-grade Autonomous Customer Support & Operations Agent for Eko's fintech platform. It transforms unstructured merchant support queries into structured outcomes (direct responses, support tickets, or escalations) using a deterministic 7-node LangGraph ReAct workflow.

---

## High-Level Component Diagram

```
┌─────────────────────────────────────────────────────────────────────┐
│                         EXTERNAL INTERFACE                          │
│                                                                     │
│   Merchant App / Partner Portal / CLI                               │
│              │                                                      │
│              ▼                                                      │
│   ┌─────────────────────┐                                           │
│   │   FastAPI Server     │  POST /query, GET /ticket/:id,           │
│   │   (src/api/main.py)  │  GET /logs/:id, GET /health              │
│   │   + SlowAPI Limiter  │  Rate: 10 req/min per IP                 │
│   └──────────┬──────────┘                                           │
└──────────────┼──────────────────────────────────────────────────────┘
               │
               ▼
┌─────────────────────────────────────────────────────────────────────┐
│                        AGENT CORE (LangGraph)                       │
│                         src/agent/loop.py                           │
│                                                                     │
│  START                                                              │
│    │                                                                │
│    ▼                                                                │
│  ┌──────────────┐    ┌──────────────┐    ┌──────────────────────┐  │
│  │ classify_node │───▶│ retrieve_node│───▶│   evaluate_node      │  │
│  │              │    │              │    │  (Gemini thinking)    │  │
│  │ Gemini 2.5F  │    │  ChromaDB    │    │                      │  │
│  │ + KB fallback│    │  similarity  │    │  "Is context enough?" │  │
│  └──────────────┘    └──────────────┘    └──────────┬───────────┘  │
│                                                     │               │
│                              ┌──────────────────────┤               │
│                              │     Router           │               │
│                              │  conf >= 0.75 AND    │               │
│                              │  sufficient          │               │
│                  ┌───────────┼───────────┐          │               │
│                  ▼           ▼           ▼          │               │
│          ┌───────────┐ ┌──────────┐ ┌──────────┐   │               │
│          │respond_   │ │ticket_   │ │escalate_ │   │               │
│          │node       │ │node      │ │node      │   │               │
│          │           │ │          │ │          │   │               │
│          │Gemini 2.5F│ │SQLite    │ │Gemini    │   │               │
│          │drafts     │ │creates   │ │thinking  │   │               │
│          │response   │ │ticket    │ │+ SQLite  │   │               │
│          └─────┬─────┘ └────┬─────┘ └────┬─────┘   │               │
│                └────────────┴────────────┘          │               │
│                             │                                       │
│                             ▼                                       │
│                      ┌─────────────┐                                │
│                      │  log_node   │                                │
│                      │             │                                │
│                      │  SQLite DB  │                                │
│                      │  + JSON FS  │                                │
│                      └─────────────┘                                │
│                             │                                       │
│                            END                                      │
└─────────────────────────────────────────────────────────────────────┘
               │
               ▼
┌─────────────────────────────────────────────────────────────────────┐
│                        STORAGE LAYER                                │
│                                                                     │
│  ┌─────────────────────┐    ┌─────────────────────────────────────┐ │
│  │    SQLite (WAL)      │    │         ChromaDB (Local)            │ │
│  │   eko_support.db     │    │         data/chroma_db/             │ │
│  │                     │    │                                     │ │
│  │  tickets table       │    │  Collection: eko_knowledge_base     │ │
│  │  interactions table  │    │  Embeddings: all-MiniLM-L6-v2      │ │
│  │  (5-conn WAL pool)   │    │  Documents: 4 Eko SOP markdowns    │ │
│  └─────────────────────┘    └─────────────────────────────────────┘ │
│                                                                     │
│  ┌─────────────────────────────────────────────────────────────────┐ │
│  │             Filesystem Audit Logs (logs/)                       │ │
│  │  interaction_<ts>_<ticket_id>.json                              │ │
│  │  escalation_<ts>_<ticket_id>.json                               │ │
│  └─────────────────────────────────────────────────────────────────┘ │
└─────────────────────────────────────────────────────────────────────┘
```

---

## Component Responsibilities

### `src/agent/loop.py` — LangGraph Workflow
- Defines the 7-node StateGraph
- Owns routing decisions via `route_after_evaluation()`
- Implements Gemini retry logic with exponential backoff (3 retries, 1s → 4s)
- Every node catches exceptions and appends to `state["error_trace"]`

### `src/agent/state.py` — AgentState Schema
- Single source of truth for all data flowing between nodes
- TypedDict with 12 keys: query, intent, severity, retrieval_chunks, confidence_score, draft_response, ticket_id, escalated, escalation_note, tool_calls_made, interaction_log, error_trace

### `src/agent/prompts.py` — System Prompts
- `EVALUATE_SYSTEM_PROMPT`: Instructs Gemini to be highly critical about RAG context sufficiency
- `RESPOND_SYSTEM_PROMPT`: Restricts response to policy facts; defines Eko terminology
- `ESCALATE_SYSTEM_PROMPT`: Formats structured ops handoff notes with actionable steps

### `src/tools/classifier.py` — Intent & Severity Classification
- Primary: Gemini 2.5 Flash (max_output_tokens=32, temperature=0.1)
- Fallback: Deterministic keyword matching (6 intents, 4 severities)
- Validates Gemini output against allowed sets before accepting

### `src/rag/pipeline.py` — Knowledge Base Ingestion
- Loads 4 Markdown SOPs from `data/knowledge_base/`
- Splits with RecursiveCharacterTextSplitter (500 char chunks, 50 overlap)
- Idempotent: checks existing chunk IDs before inserting to ChromaDB

### `src/rag/retriever.py` — Similarity Search
- Queries ChromaDB with `all-MiniLM-L6-v2` embeddings
- Returns top-3 chunks with cosine similarity scores
- Normalizes scores to 0.0–1.0 confidence scale

### `src/tools/tickets.py` — Ticket Lifecycle
- Creates tickets with EKO-YYYY-NNNN sequential IDs
- Maps severity → assigned_to queue per CLAW.md SLA table
- Supports create, get, update, list with status/severity filters

### `src/tools/escalation.py` — Escalation Coordinator
- Writes JSON escalation event log first (filesystem priority)
- Then updates SQLite ticket status to ESCALATED
- On DB write failure: marks `escalation_failed=True` but preserves FS audit log

### `src/db/database.py` — SQLite Connection Pool
- Thread-safe pool (max 5 connections, `queue.Queue`)
- WAL journal mode for concurrent read/write
- Foreign key enforcement, auto-commit/rollback context manager

### `src/api/main.py` — FastAPI Application
- Lifespan: validates env vars → initializes DB → ingests RAG on startup
- Rate limiting: 10 req/min per IP (SlowAPI)
- Structured JSON request/response logging middleware
- Endpoints: `/query`, `/ticket/{id}`, `/tickets`, `/logs/{id}`, `/health`

---

## Data Flow — Detailed

### Happy Path (High-Confidence Direct Answer)

1. `POST /query` with merchant query
2. `classify_node`: Gemini returns `PAYMENT_ISSUE`, `MEDIUM`
3. `retrieve_node`: ChromaDB returns 3 chunks with confidence 0.87
4. `evaluate_node`: Gemini thinking evaluates → `is_context_sufficient: true`
5. Router: conf >= 0.75 AND sufficient → `respond_node`
6. `respond_node`: Gemini drafts policy-grounded response
7. `log_node`: writes to SQLite `interactions` + `logs/interaction_<ts>_None.json`
8. API response: `outcome: "ANSWERED"`, `response: "..."`, `ticket_id: null`

### Escalation Path (CRITICAL Severity)

1. `POST /query` with RBI ombudsman threat
2. `classify_node`: Gemini returns `ESCALATION_REQUIRED`, `CRITICAL`
3. `retrieve_node`: Returns partial chunks, confidence 0.54
4. `evaluate_node`: Severity is CRITICAL → **skips** LLM evaluation, fast-tracks
5. Router: severity = CRITICAL → `escalate_node`
6. `escalate_node`:
   - Creates ticket → `EKO-2026-NNNN`
   - Gemini thinking drafts structured ops handoff note
   - `escalate_issue()` writes `logs/escalation_<ts>_EKO-2026-NNNN.json`
   - Updates ticket status to ESCALATED in SQLite
7. `log_node`: writes interaction record
8. API response: `outcome: "ESCALATED"`, `escalated: true`, `escalation_note: "..."`, `ticket_id: "EKO-2026-NNNN"`

---

## Confidence Thresholds

| Threshold | Value | Source |
|---|---|---|
| `CONFIDENCE_HIGH_THRESHOLD` | 0.75 (default) | `.env` configurable |
| `CONFIDENCE_LOW_THRESHOLD` | 0.50 (default) | `.env` configurable |

Both thresholds are runtime-configurable via environment variables without code changes.

---

## Failure Modes & Degraded Operation

| Failure | Degraded Behavior |
|---|---|
| Gemini API down | Rule-based keyword classifier + confidence-based routing |
| ChromaDB empty | confidence=0.0 → all queries escalate to ops queue |
| SQLite locked | Connection pool blocks then raises (surfaces in error_trace) |
| Log dir unwritable | Error logged to stderr, response still returned |
| Any single node crash | Exception caught, error_trace updated, graph continues |
