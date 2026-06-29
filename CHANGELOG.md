# Changelog

## [1.0.0] - 2026-06-29
### Added
- Complete SUBMISSION.md with all required deliverable sections
- Comprehensive docs/architecture.md with ASCII component diagrams and data flow
- CLAW.md v1.0.0 specification: 7-node LangGraph ReAct workflow diagram, DB schema, API contract
- Full 7-node LangGraph state machine: classify → retrieve → evaluate → respond/ticket/escalate → log
- Gemini 2.5 Flash integration: intent classification, severity scoring, context evaluation, response drafting, escalation notes
- ChromaDB local vector store with all-MiniLM-L6-v2 embeddings over 4 Eko SOP documents
- SQLite WAL connection pool (5 connections) with tickets + interactions tables
- FastAPI server with rate limiting (10 req/min), CORS, structured JSON logging
- Dual-write audit logging: SQLite interactions table + JSON filesystem
- Escalation matrix: 4 severity tiers mapped to ops roles, SLAs, and alert channels
- Rule-based fallback classifiers for Gemini API failure resilience
- Exponential backoff retry logic for Gemini API calls (3 retries, 1s → 4s)
- Full test suite: test_agent, test_api, test_tools, test_utils, conftest

## [0.2.0] - 2026-06-28
### Added
- Environment configuration validation on startup
- Retry logic for Gemini API calls
- Health check endpoint
- In-session tool result caching

### Fixed
- None response handling in agent state machine
- Ticket status enum values

### Refactored
- Centralized logging setup
- Extracted agent utilities into shared module

