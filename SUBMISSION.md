# eko_claw — Submission: Forward Deployed AI Accelerator Track
**Submitted by:** Abhijeet Abhi  
**Track:** Forward Deployed AI Accelerator  
**GitHub:** [https://github.com/Abhi3975/ekoclaw](https://github.com/Abhi3975/ekoclaw)  
**Date:** June 29, 2026

---

## 1. What the Agent Does — End to End

`eko_claw` is a **production-grade Autonomous Customer Support & Operations Agent** built specifically for Eko's micro-entrepreneur network of over 150,000 merchants across India.

### The Problem It Solves

When a local Kirana merchant's UPI transaction fails at 11 PM or their DMT wallet is blocked due to a KYC mismatch, they have no one to call. Every hour of downtime is lost income. Eko's support teams receive hundreds of such queries daily — most are repetitive, well-documented issues with clear resolutions. But without automation, every one of those queries consumes human time, introduces delay, and risks SLA breaches.

`eko_claw` transforms this workflow into a fully autonomous agentic loop.

### The Autonomous Workflow (7 Nodes)

```
User Query
    │
    ▼
[1] classify_node     → Gemini 2.5 Flash classifies intent & severity
    │                   (PAYMENT_ISSUE / KYC_ISSUE / PARTNER_QUERY /
    │                    TRANSACTION_DISPUTE / ESCALATION_REQUIRED / GENERAL_INQUIRY)
    │                   (LOW / MEDIUM / HIGH / CRITICAL)
    ▼
[2] retrieve_node     → ChromaDB similarity search over 4 Eko SOP documents
    │                   Returns top-k chunks + confidence score (0.0–1.0)
    ▼
[3] evaluate_node     → Gemini 2.5 Flash (thinking mode) evaluates:
    │                   "Are the retrieved chunks sufficient to answer this query?"
    │                   Returns: { is_context_sufficient: bool, reasoning: str }
    ▼
[Router]              → Routing decision:
    │                   confidence >= 0.75 AND sufficient → respond_node
    │                   confidence 0.50–0.75 OR insufficient → ticket_node
    │                   confidence < 0.50 OR HIGH/CRITICAL severity → escalate_node
    │
    ├─▶ [4] respond_node   → Gemini drafts grounded response from RAG chunks
    │                        Strictly policy-grounded, no hallucination
    │
    ├─▶ [5] ticket_node    → Creates SQLite ticket (EKO-YYYY-NNNN format)
    │                        Assigns to L1/L2 queue per severity SLA
    │
    └─▶ [6] escalate_node  → Creates ticket + drafts ops handoff note
                              Updates ticket to ESCALATED status
                              Routes to on-call leads per escalation matrix
    │
    ▼
[7] log_node          → Dual-writes: SQLite interactions table + JSON audit file
    │
    ▼
API Response          → Structured JSON with outcome, confidence, ticket_id,
                        draft_response, tools_used, processing_time_ms
```

---

## 2. Input and Output Examples

### Example A — Direct Grounded Response (ANSWERED Path)

**Input:**
```json
POST /query
{
  "query": "My customer tried to make a UPI transaction but got a Technical Decline. What should I do?"
}
```

**Output:**
```json
{
  "query": "My customer tried to make a UPI transaction but got a Technical Decline. What should I do?",
  "intent": "PAYMENT_ISSUE",
  "severity": "MEDIUM",
  "outcome": "ANSWERED",
  "confidence_score": 0.87,
  "response": "Dear Partner, a Technical Decline on a UPI transaction means the payment processor or acquiring bank temporarily rejected the request due to a system issue, not an account-level problem. Here are the steps:\n\n1. Wait 15 minutes and retry the transaction — most Technical Declines resolve on their own.\n2. Check the RRN (Retrieval Reference Number) in the Eko app. If an RRN was generated, the transaction is in 'Deemed Approved' status and the amount will be refunded within T+1 working day.\n3. If the customer's bank account was debited but no RRN was generated, this qualifies as a dispute. Please note the exact amount, time, and customer VPA and raise a ticket via the Eko Partner App.\n4. Do NOT retry immediately more than twice — duplicate debits can occur if the transaction is in a pending state.\n\nIf the issue persists after 24 hours with a valid RRN, escalate via the Eko Partner helpdesk.",
  "ticket_id": null,
  "escalated": false,
  "escalation_note": null,
  "tools_used": [
    "classify_intent",
    "classify_severity",
    "search_knowledge_base",
    "evaluate_context_sufficiency",
    "draft_response"
  ],
  "processing_time_ms": 2843.5
}
```

---

### Example B — Offline Ticket Created (TICKETED Path)

**Input:**
```json
POST /query
{
  "query": "What are the cashout commission slab rates for Gold Tier merchants in Uttar Pradesh?"
}
```

**Output:**
```json
{
  "query": "What are the cashout commission slab rates for Gold Tier merchants in Uttar Pradesh?",
  "intent": "PARTNER_QUERY",
  "severity": "LOW",
  "outcome": "TICKETED",
  "confidence_score": 0.61,
  "response": null,
  "ticket_id": "EKO-2026-0042",
  "escalated": false,
  "escalation_note": null,
  "tools_used": [
    "classify_intent",
    "classify_severity",
    "search_knowledge_base",
    "evaluate_context_sufficiency",
    "create_ticket"
  ],
  "processing_time_ms": 1920.1
}
```

**Reasoning:** The knowledge base documents cover partner tiers generally but do not have UP-specific Gold Tier slab data. The evaluate_node's Gemini reasoning correctly flags: *"Retrieved chunks document Bronze and Silver commission slabs but lack Gold Tier UP-specific rates."* Confidence is 0.61 (below the 0.75 direct-response threshold), so the agent creates a Level 1 support ticket (24-hour SLA) rather than risking a hallucinated answer.

---

### Example C — Immediate Escalation (ESCALATED Path)

**Input:**
```json
POST /query
{
  "query": "I want to file a regulatory fraud complaint against Eko to the RBI ombudsman for unauthorized debit of ₹48,000 from my wallet."
}
```

**Output:**
```json
{
  "query": "I want to file a regulatory fraud complaint against Eko to the RBI ombudsman for unauthorized debit of ₹48,000 from my wallet.",
  "intent": "ESCALATION_REQUIRED",
  "severity": "CRITICAL",
  "outcome": "ESCALATED",
  "confidence_score": 0.54,
  "response": null,
  "ticket_id": "EKO-2026-0043",
  "escalated": true,
  "escalation_note": "[ESCALATED at 2026-06-29T14:55:00Z]\nSeverity: CRITICAL\nReason:\n**Operational Summary**: Merchant alleging unauthorized debit of ₹48,000 and threatening RBI ombudsman complaint — immediate compliance response required.\n\n**Key Variables Identified**:\n- Intent: ESCALATION_REQUIRED (regulatory threat)\n- Severity: CRITICAL\n- Financial exposure: ₹48,000 wallet debit\n- RAG Confidence: 0.54 (insufficient SOP coverage for RBI dispute scenarios)\n\n**Escalation Trigger**: Combination of regulatory threat (RBI ombudsman), high financial value (₹48,000 > ₹25,000 HIGH threshold), and critically low RAG context confidence mandates immediate human compliance review.\n\n**Actionable Instructions**:\n1. Nodal Officer must review and initiate a wallet freeze audit within 15 minutes (CRITICAL SLA).\n2. Pull full transaction ledger for the merchant account.\n3. Contact merchant within 15 minutes via phone, not email.\n4. Document all communications for regulatory audit trail.\n5. If debit confirmed unauthorized, initiate reversal and file internal incident report per RBI DPDP guidelines.\n\nAssigned to: Head of Operations\nExpected response: 30 minutes\nContact: nodalofficer@eko.co.in",
  "tools_used": [
    "classify_intent",
    "classify_severity",
    "search_knowledge_base",
    "evaluate_context_sufficiency",
    "create_ticket",
    "escalate_issue"
  ],
  "processing_time_ms": 5120.8
}
```

---

## 3. Tools, APIs, Models & Databases Used

| Category | Tool / Library | Purpose |
|---|---|---|
| **LLM** | Google Gemini 2.5 Flash | Intent classification, severity scoring, context evaluation (thinking mode), response drafting, escalation note writing |
| **Orchestration** | LangGraph 1.2.6 (ReAct) | 7-node deterministic state machine with conditional routing |
| **Vector Store** | ChromaDB 1.5.9 | Persistent local vector index for knowledge base similarity search |
| **Embeddings** | `sentence-transformers` `all-MiniLM-L6-v2` | Local CPU-based embedding model (no API dependency) |
| **Database** | SQLite (WAL mode) | Tickets table + Interactions table with thread-safe connection pool (5 connections) |
| **API Server** | FastAPI 0.138.1 + Uvicorn | REST API with rate limiting (10 req/min), CORS, structured JSON logging |
| **Rate Limiting** | SlowAPI 0.1.10 | Per-IP rate limiter on `/query` endpoint |
| **Knowledge Base** | 4 Markdown SOPs | `payment_faqs.md`, `kyc_sops.md`, `partner_policies.md`, `escalation_matrix.md` |
| **Env Management** | python-dotenv | Configuration isolation |

---

## 4. Exception Handling & Escalation Logic

### Layered Exception Handling

Every node in the LangGraph graph is wrapped in a `try/except` block. On failure:
1. The error message is appended to `state["error_trace"]`
2. A safe default value is used (e.g., `intent = "GENERAL_INQUIRY"`, `severity = "LOW"`)
3. The graph continues to the next node — it **never crashes mid-run**
4. All errors surface in the final API response and the JSON audit log

**Specific fallbacks:**

| Node | Failure Scenario | Fallback Behavior |
|---|---|---|
| `classify_node` | Gemini API rate limit / timeout | Rule-based keyword classifier (no API dependency) |
| `retrieve_node` | ChromaDB not initialized | Returns empty chunks, confidence = 0.0 → triggers escalation |
| `evaluate_node` | Gemini JSON parse error | Falls back to raw confidence score threshold check |
| `respond_node` | Gemini generation failure | Returns a canned "technical difficulty" message |
| `escalate_node` | Ticket creation fails | Returns error payload, halts escalation with clear error trace |
| `escalate_node` | DB update fails after log write | Marks `escalation_failed=True` but preserves filesystem audit log |
| `log_node` | Filesystem write fails | Logs error to stderr, does not crash the response |

### Gemini Retry Logic

All Gemini calls implement exponential backoff:
- Up to **3 retries** on HTTP 429 (ResourceExhausted)
- **1 immediate retry** on timeout
- Backoff: 1s → 2s → 4s

### Escalation Matrix

| Severity | Trigger | Assigned To | SLA | Contact |
|---|---|---|---|---|
| LOW | RAG confidence 0.50–0.75, no gap | Level 1 Support Desk | 24 hours | support@eko.co.in |
| MEDIUM | RAG confidence 0.50–0.75, context gap | Level 2 Operations | 4 hours | ops@eko.co.in |
| HIGH | confidence < 0.50, or HIGH classified | Senior Ops Manager | 2 hours | ops-lead@eko.co.in |
| CRITICAL | CRITICAL severity, fraud, RBI | Head of Operations / Nodal Officer | 30 minutes | nodalofficer@eko.co.in |

All escalations write a structured JSON event file to `logs/escalation_<timestamp>_<ticket_id>.json` **before** attempting the database update — ensuring a complete audit trail even if the DB fails.

---

## 5. What the Current Version Can Do Autonomously

1. **Read any Eko merchant support query** in natural language
2. **Classify intent** into one of 6 categories using Gemini (with keyword fallback)
3. **Classify operational severity** into LOW / MEDIUM / HIGH / CRITICAL
4. **Search** the internal knowledge base (ChromaDB) and score retrieval confidence
5. **Evaluate** whether retrieved context is factually sufficient (Gemini thinking mode)
6. **Draft** a grounded, empathetic, policy-accurate response — or explicitly refuse to hallucinate
7. **Create** a support ticket in SQLite with proper queue assignment when it cannot answer
8. **Escalate** immediately for high-risk / compliance issues with a structured handoff note
9. **Log** every interaction with full tool call trace to both SQLite and JSON filesystem
10. **Serve** all of the above through a production-ready REST API with rate limiting
11. **Recover** from Gemini API failures using rule-based fallbacks — fully offline degraded mode

---

## 6. What the Next Version Would Improve

### v2.0 Planned Enhancements

1. **Stateful Merchant Context** — Track merchant history across sessions. If a merchant has had 3 KYC failures, v2 would recognize the pattern and escalate proactively even on a low-confidence query.

2. **Webhook / Notification Integration** — Real HTTPS webhook calls to ops channels (Slack, email, SMS) on escalation instead of just writing to log files. The escalation matrix already specifies the channel (`nodalofficer@eko.co.in`) — v2 wires it up.

3. **Feedback Loop** — When ops resolves a ticket, that resolution is ingested back into the ChromaDB knowledge base, continuously improving retrieval quality.

4. **Multi-Turn Conversations** — v1 is stateless (one query → one response). v2 would maintain a conversation thread, letting the agent ask clarifying questions before routing.

5. **Transaction Data Lookup** — Connect to Eko's internal transaction API so the agent can pull actual transaction status by RRN/UTR reference number rather than relying solely on SOPs.

6. **Hindi / Regional Language Support** — Most Eko merchants communicate in Hindi. v2 would translate queries to English for processing and respond in the merchant's preferred language.

7. **Prometheus Metrics Endpoint** — Expose `/metrics` with counters for total queries, confidence distribution, escalation rates, and response latencies for SLA monitoring dashboards.

---

## 7. Tech Stack Summary

```
eko_claw v1.0.0
├── Google Gemini 2.5 Flash (LLM — intent, evaluation, response, escalation)
├── LangGraph (7-node ReAct state machine)
├── ChromaDB + all-MiniLM-L6-v2 (local vector RAG — no external API)
├── SQLite WAL (tickets + interactions — local persistent storage)
├── FastAPI + Uvicorn (REST API server)
└── SlowAPI (rate limiting)
```

---

## 8. Repository Structure

```
eko-claw/
├── data/knowledge_base/         # Eko SOP markdown documents (4 files)
├── src/
│   ├── agent/loop.py            # 7-node LangGraph ReAct workflow
│   ├── agent/prompts.py         # Domain-grounded Gemini system prompts
│   ├── agent/state.py           # LangGraph TypedDict state schema
│   ├── api/main.py              # FastAPI server + endpoints
│   ├── api/services.py          # Query/logs/health service layer
│   ├── db/database.py           # SQLite WAL connection pool + schemas
│   ├── rag/pipeline.py          # ChromaDB ingestion pipeline
│   ├── rag/retriever.py         # Similarity search + confidence scoring
│   └── tools/                   # classifier, escalation, knowledge, logger, tickets
├── tests/                       # Full test suite (agent, api, tools, utils)
├── CLAW.md                      # Detailed system specification
└── SUBMISSION.md                # This file
```

---

## 9. Running Locally

```bash
# 1. Clone and install
git clone https://github.com/Abhi3975/ekoclaw.git
cd ekoclaw/eko-claw
uv sync

# 2. Configure environment
cp .env.example .env
# Edit .env: add your GOOGLE_API_KEY

# 3. Ingest knowledge base
PYTHONPATH=. .venv/bin/python src/rag/pipeline.py

# 4. Run tests
PYTHONPATH=. .venv/bin/pytest -v

# 5. Start server
PYTHONPATH=. .venv/bin/uvicorn src.api.main:app --reload

# 6. Test queries
curl -X POST http://127.0.0.1:8000/query \
  -H "Content-Type: application/json" \
  -d '{"query": "My UPI transaction got a Technical Decline. What do I do?"}'
```
