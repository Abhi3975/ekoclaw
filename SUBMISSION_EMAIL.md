# Submission Email Draft

**To:** abhishek@eko.co.in  
**CC:** lokesh@newtonsource.org, pooja@eko.co.in, navin@eko.co.in, abhinav@eko.co.in  
**Subject:** eko_claw — Forward Deployed AI Accelerator Track Submission | Abhijeet Abhi

---

Dear Abhishek,

Thank you for the detailed brief and for the opportunity to build something real.

I am submitting my project for the **Forward Deployed AI Accelerator Track**.

**GitHub Repository:** https://github.com/Abhi3975/ekoclaw

---

### What I Built: eko_claw — Autonomous Support & Operations Agent

I built `eko_claw`, a production-grade Autonomous Customer Support & Operations Agent for Eko's micro-entrepreneur network.

The core problem I targeted: Eko's merchant partners — Kirana shop owners running on thin margins — need support at all hours. A blocked KYC or a failed UPI transaction at 11 PM means lost income. Support teams handle hundreds of repetitive queries daily. I built an autonomous agent that resolves, tickets, or escalates each query end-to-end without human intervention.

---

### The Agent Workflow (7 Nodes — LangGraph ReAct)

1. **classify_node** — Gemini 2.5 Flash classifies intent (PAYMENT_ISSUE, KYC_ISSUE, PARTNER_QUERY, TRANSACTION_DISPUTE, ESCALATION_REQUIRED, GENERAL_INQUIRY) and severity (LOW / MEDIUM / HIGH / CRITICAL)
2. **retrieve_node** — ChromaDB similarity search over 4 Eko SOP documents; computes RAG confidence score
3. **evaluate_node** — Gemini (thinking mode) critically evaluates: "Is the retrieved context sufficient to answer without hallucinating?"
4. **Router** — Deterministic routing: confidence ≥ 0.75 + sufficient → respond; 0.50–0.75 or gap → ticket; < 0.50 or HIGH/CRITICAL → escalate
5. **respond_node** — Gemini drafts grounded, policy-accurate response using only retrieved SOP facts
6. **ticket_node** — Creates SQLite ticket (EKO-YYYY-NNNN), assigns to correct queue per severity SLA
7. **escalate_node** — Creates ticket + Gemini drafts structured ops handoff note + updates ticket to ESCALATED
8. **log_node** — Dual-writes to SQLite interactions table + JSON filesystem audit log

---

### Input / Output Examples

**Example 1 — Direct Grounded Answer (PAYMENT_ISSUE, MEDIUM):**
- Query: "My customer's UPI transaction got a Technical Decline. What should I do?"
- Outcome: ANSWERED — agent retrieves UPI failure SOP, drafts step-by-step resolution including RRN tracking and T+1 refund timeline
- Confidence: 0.87 | Tools: classify_intent → search_knowledge_base → evaluate_context → draft_response

**Example 2 — Offline Ticket Created (PARTNER_QUERY, LOW):**
- Query: "What are Gold Tier cashout commission slab rates for UP?"
- Outcome: TICKETED — agent correctly identifies that UP-specific Gold Tier data is absent from knowledge base; creates EKO-2026-NNNN, assigns to L1 Support (24-hour SLA)
- Confidence: 0.61

**Example 3 — Immediate Escalation (ESCALATION_REQUIRED, CRITICAL):**
- Query: "I want to file an RBI ombudsman complaint for unauthorized debit of ₹48,000"
- Outcome: ESCALATED — ticket created, Gemini drafts structured ops handoff note with wallet freeze instructions, assigned to Nodal Officer with 30-minute SLA
- Confidence: 0.54

---

### Tools, APIs, Models & Databases

- **Gemini 2.5 Flash** — intent classification, severity scoring, context evaluation (thinking mode), response drafting, escalation note generation
- **LangGraph** — deterministic 7-node ReAct state machine with conditional routing
- **ChromaDB + all-MiniLM-L6-v2** — local vector RAG (no external API, fully offline-capable)
- **SQLite WAL** — tickets + interactions tables with 5-connection thread-safe pool
- **FastAPI** — REST API with rate limiting (10 req/min), CORS, structured JSON logging
- **Knowledge Base** — 4 Eko SOP markdown documents (payment FAQs, KYC procedures, partner policies, escalation matrix)

---

### Exception Handling & Escalation Logic

Every node catches exceptions, appends to `error_trace`, and continues — the agent never crashes mid-run. Specific resilience layers:
- Gemini API failure → rule-based keyword classifier (fully offline degraded mode)
- ChromaDB not ready → confidence = 0.0 → all queries route to escalation queue
- SQLite failure → error surfaces in API response with full trace
- Escalation log written to filesystem **before** DB update — audit trail survives DB failures
- Gemini rate limits → exponential backoff (3 retries, 1s → 2s → 4s)

---

### What the Current Version Can Do Autonomously

- Read any merchant query in natural language
- Classify intent + severity (Gemini + rule-based fallback)
- Retrieve relevant Eko policy context and score confidence
- Decide independently: answer, ticket, or escalate
- Draft responses grounded strictly in SOPs — refuses to hallucinate
- Create support tickets with proper queue assignment
- Escalate CRITICAL issues with structured handoff notes for ops leads
- Log every interaction with full tool call audit trail
- Serve all of this through a production API with rate limiting

---

### What Version 2 Would Improve

1. **Stateful merchant context** — recognize repeat issues across sessions
2. **Webhook integration** — real Slack/SMS/email alerts on escalation
3. **Feedback loop** — ingest resolved ticket resolutions back into ChromaDB
4. **Multi-turn conversations** — agent asks clarifying questions before routing
5. **Live transaction lookup** — query Eko's transaction API by RRN/UTR
6. **Hindi / regional language support** — translate → process → respond in merchant's language
7. **Prometheus metrics** — expose `/metrics` for SLA monitoring dashboards

---

### Repository Structure

The repository contains production-grade code organized as:

```
eko-claw/
├── CLAW.md          # Full system specification
├── SUBMISSION.md    # This submission document (detailed version)
├── docs/architecture.md  # Architecture diagrams + data flow
├── src/agent/       # LangGraph workflow, state schema, prompts
├── src/api/         # FastAPI server + service layer
├── src/db/          # SQLite connection pool + schemas
├── src/rag/         # ChromaDB pipeline + retriever
├── src/tools/       # classifier, escalation, knowledge, logger, tickets
├── tests/           # Full test suite (agent, api, tools, utils)
└── data/knowledge_base/  # 4 Eko SOP documents
```

I built this because the problem genuinely resonated with me. Eko's mission to serve micro-entrepreneurs who depend on these tools daily is meaningful — and I believe autonomous agents like this are the right approach to providing them with reliable, 24/7 support at scale.

I look forward to your feedback.

Best regards,  
Abhijeet Abhi

---
*Full submission details, I/O examples, and architecture: [SUBMISSION.md](https://github.com/Abhi3975/ekoclaw/blob/main/eko-claw/SUBMISSION.md)*  
*Technical specification: [CLAW.md](https://github.com/Abhi3975/ekoclaw/blob/main/eko-claw/CLAW.md)*  
*System architecture: [docs/architecture.md](https://github.com/Abhi3975/ekoclaw/blob/main/eko-claw/docs/architecture.md)*
