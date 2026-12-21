# TruthDecay — Epistemic Echo-Chamber & Circular AI-Hallucination Detector

> **DevSprint 2027 (National Online Hackathon by IBM User Group Jalandhar)** · Track: **Artificial Intelligence & Generative AI**

As AI-generated content floods the web and enterprise wikis, newer LLMs and RAG pipelines increasingly ground on *older AI hallucinations*. A fabricated CLI flag, fake API parameter, or wrong technical claim gets paraphrased across 10+ blogs—creating **Circular AI-to-AI Corroboration (Epistemic Echo Chambers)** that fool both humans and standard fact-checkers into seeing "consensus."

**TruthDecay** solves this by:
1. **Building an Epistemic Provenance Graph** that detects whether citations are independent primary anchors (RFCs, official docs, git commits) or circular AI-echo clusters.
2. **Running a Ground-Truth Micro-Sandbox** (`shell=False`, allowlisted read-only introspection) to verify or refute technical/code/CLI claims with real `stdout` and exit-code proof.
3. **Scoring Epistemic Independence (0–100)** and generating a 20-second spoken **Epistemic Risk Briefing** (ElevenLabs API with local Web Speech fallback).

---

## Quickstart

### 1. Backend (`/backend` — Python + FastAPI)
```bash
cd backend
python -m venv .venv
# Windows PowerShell:
.\.venv\Scripts\Activate.ps1
# macOS/Linux:
# source .venv/bin/activate

pip install -r requirements.txt
uvicorn app.main:app --reload --port 8000
```
- Interactive Swagger / OpenAPI docs: `http://localhost:8000/docs`
- Run unit & API tests:
  ```bash
  pytest -v
  ```

### 2. Frontend (`/frontend` — Next.js App Router + React Flow)
```bash
cd frontend
npm install
npm run dev
```
- Open `http://localhost:3000`
- Use the **3 pre-loaded 1-click Demo Scenarios** in the Input Studio to test TruthDecay in 5 seconds.

### 3. Environment Variables (`.env.example`)
All external API keys are optional—TruthDecay runs cleanly out-of-the-box with deterministic local fallbacks:
- `ADAPTION_API_KEY`: Optional Adaption echo-fingerprint hook.
- `ELEVENLABS_API_KEY`: Optional ElevenLabs TTS for the 20s Risk Briefing.
- `CORS_ORIGINS`: Comma-separated allowed frontend origins (default: `http://localhost:3000,http://127.0.0.1:3000`).
- `NEXT_PUBLIC_API_URL`: Backend URL for the Next.js frontend (default: `http://localhost:8000`).

---

## Documentation
- [ARCHITECTURE.md](./ARCHITECTURE.md) — System architecture diagram, epistemic scoring math, and sandbox/SSRF security model.
- [docs/API.md](./docs/API.md) — Full REST API reference & sample payloads.
- [docs/DEMO_SCRIPT.md](./docs/DEMO_SCRIPT.md) — 3-minute DevSprint 2027 pitch & live demo script.
