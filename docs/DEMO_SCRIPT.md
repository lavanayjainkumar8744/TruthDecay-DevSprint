# TruthDecay — 3-Minute Demo Script (DevSprint 2027)

## 0:00 – 0:40 | The Problem
- Show how AI-generated blogs copy each other's hallucinations (e.g., a fabricated `uvicorn --zero-trust-auto` flag or `APIRouter(auto_zero_trust=True)`).
- Standard fact-checkers count mentions and see "consensus." TruthDecay asks: **are these 5 sources independent, or 5 echoes of 1 hallucination?**

## 0:40 – 1:20 | Architecture & Tech Stack
- **Backend:** Python + FastAPI (`/docs` OpenAPI), NetworkX directed provenance graph + cycle detection, and an isolated `shell=False` Micro-Sandbox.
- **Frontend:** Next.js App Router + Tailwind CSS + interactive React Flow (`dagre` layout).

## 1:20 – 2:35 | Live Demonstration (3 One-Click Scenarios)
1. **Scenario 1 — Circular AI Blog Echo-Chamber:** Click to show red `AI_ECHO_CLUSTER` nodes, animated `(LOOP)` cycle edges, Independence Score dropping below 25, and `CRITICAL` risk.
2. **Scenario 2 — Hallucinated CLI Flag Caught by Sandbox:** Click to show the cyan `GROUND_TRUTH_EXECUTION` node running `uvicorn --help` and proving `--zero-trust-auto` does not exist.
3. **Scenario 3 — Verified Primary RFC Ground-Truth:** Click to show emerald `PRIMARY_ANCHOR`s (RFC 9110 + Python docs) + live sandbox proof (`HTTPStatus.TOO_MANY_REQUESTS == 429`), yielding a high Independence Score (`LOW` risk).
4. Click **Play Risk Briefing** and **Export Markdown/JSON** to show the audit report.

## 2:35 – 3:00 | Impact & Wrap-Up
- Protects RAG pipelines, developer docs, and enterprise wikis from epistemic model collapse.
