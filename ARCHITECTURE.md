# TruthDecay Architecture

## System Overview

```mermaid
flowchart LR
    U["User / Judge UI (Next.js + React Flow)"] -->|POST /api/analyze| API["FastAPI Gateway (/docs OpenAPI)"]
    API --> EXT["Claim & Citation Extractor (SSRF-Safe URL / MD / Text)"]
    EXT --> SB["Micro-Sandbox Verifier (AST + shell=False Allowlist)"]
    EXT --> PROV["Epistemic Provenance Graph Engine (NetworkX)"]
    SB -->|GROUND_TRUTH_EXECUTION Node| PROV
    PROV --> INT["Adapters: Adaption + ElevenLabs (w/ Local Fallback)"]
    INT --> API
    API -->|Graph + Score + Sandbox Proof + Briefing| U
```

## Epistemic Provenance & Cycle Detection (`backend/app/provenance.py`)
1. **Fingerprinting & Similarity:** Each source excerpt is normalized into token sets and 3-word shingles (`compute_similarity`), producing a deterministic `sha256` fingerprint (`fp_...`) and blended Jaccard/shingle similarity score in `[0.0, 1.0]`.
2. **Directed Graph Construction:**
   - Explicit `cites` references create `CITES` edges.
   - Non-primary source pairs with similarity `>= 0.52` receive `PARAPHRASES` edges.
3. **Cycle & Echo-Cluster Detection:**
   - `networkx.simple_cycles` identifies circular citation loops (`is_cycle_edge = true`).
   - Connected components of paraphrasing/cyclic non-primary sources are grouped into `AI_ECHO_CLUSTER`s.
4. **Epistemic Independence Score (0–100):**
   - Rewards independent `PRIMARY_ANCHOR`s (`primary_spec`, `official_docs`, `git_commit`) and `GROUND_TRUTH_EXECUTION` verification.
   - Penalizes citation cycles, echo clusters, high paraphrase similarity with zero primary anchors, and sandbox refutations.

## Security Model
- **Micro-Sandbox (`backend/app/sandbox.py`):**
  - Strictly uses `subprocess.run(..., shell=False, timeout=5.0)`.
  - Only executes an explicit allowlist of read-only inspection checks (`--help` on allowlisted modules, AST-validated `http.HTTPStatus` checks, and `inspect.signature` parameter checks).
  - Truncates `stdout` (1500 chars) and `stderr` (800 chars).
- **SSRF Guard (`backend/app/extractor.py`):**
  - `is_safe_public_url` restricts URLs to `http`/`https`, resolves DNS, and blocks private, loopback, link-local, multicast, and reserved IP ranges with an 8s timeout and `follow_redirects=False`.
