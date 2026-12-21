# TruthDecay REST API Reference

Base URL (local): `http://localhost:8000`  
Interactive Swagger UI: `http://localhost:8000/docs`

## Endpoints

### `GET /api/health`
Returns service status and capability flags (`sandbox`, `adaption_configured`, `elevenlabs_configured`).

### `GET /api/scenarios`
Returns the 3 pre-loaded 1-click Demo Scenarios:
1. `circular-echo-chamber` — Circular AI Blog Echo-Chamber
2. `hallucinated-flag-sandbox` — Hallucinated CLI Flag Caught by Sandbox
3. `verified-primary-rfc` — Verified Primary RFC Ground-Truth

### `POST /api/analyze`
Runs claim extraction, Epistemic Provenance Graph analysis, optional Micro-Sandbox verification, and optional 20-second briefing generation.

**Example Request:**
```json
{
  "input_type": "text",
  "content": "In production, run `uvicorn app.main:app --zero-trust-auto` to enable built-in hardware-backed token verification in Uvicorn.",
  "run_sandbox": true,
  "include_briefing": true
}
```
