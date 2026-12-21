from __future__ import annotations

import os
import secrets
from datetime import datetime, timezone
from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware

from .extractor import extract_sources_and_claims
from .integrations import generate_briefing, is_adaption_configured
from .models import (
    AnalyzeRequest,
    AnalyzeResponse,
    HealthResponse,
    ScenariosResponse,
    SourceStatusItem,
)
from .probe import router as probe_router
from .provenance import build_provenance_analysis
from .sandbox import verify_claims_in_sandbox
from .scenarios import DEMO_SCENARIOS
from .security import SecurityMiddleware

app = FastAPI(
    title="TruthDecay API",
    description=(
        "Epistemic Echo-Chamber & Circular AI-Hallucination Detector. "
        "Maps claims into an Epistemic Provenance Graph, detects circular AI-to-AI corroboration, "
        "and verifies technical claims inside an isolated Ground-Truth Micro-Sandbox."
    ),
    version="0.1.0",
    docs_url="/docs",
    redoc_url="/redoc",
)

_raw_origins = os.getenv("CORS_ORIGINS", "http://localhost:3000,http://127.0.0.1:3000")
_origins = [o.strip() for o in _raw_origins.split(",") if o.strip()]

app.add_middleware(SecurityMiddleware)
app.add_middleware(
    CORSMiddleware,
    allow_origins=_origins,
    allow_credentials=False,
    allow_methods=["GET", "POST", "OPTIONS"],
    allow_headers=["Content-Type"],
)
app.include_router(probe_router)


@app.get("/api/health", response_model=HealthResponse, tags=["System"])
def health_check() -> HealthResponse:
    """Return minimal service liveness without leaking internal config or credential state."""
    return HealthResponse()


@app.get("/api/scenarios", response_model=ScenariosResponse, tags=["Demo"])
def get_scenarios() -> ScenariosResponse:
    """Return 3 pre-loaded 1-click Demo Scenarios for rapid evaluation."""
    return ScenariosResponse(scenarios=DEMO_SCENARIOS)


@app.post("/api/analyze", response_model=AnalyzeResponse, tags=["Analysis"])
def analyze_claim(req: AnalyzeRequest) -> AnalyzeResponse:
    """Extract claims, build Epistemic Provenance Graph, and run Micro-Sandbox verification."""
    try:
        _, raw_claims, sources = extract_sources_and_claims(req)
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc
    except Exception as exc:
        raise HTTPException(status_code=502, detail="Unable to fetch or parse the supplied input.") from exc

    sandbox_results = verify_claims_in_sandbox(raw_claims) if req.run_sandbox else []

    claims, overall_score, risk_level, metrics, graph = build_provenance_analysis(
        raw_claims=raw_claims,
        sources=sources,
        sandbox_results=sandbox_results,
    )

    briefing = None
    if req.include_briefing:
        sb_summary = sandbox_results[0].summary if sandbox_results else None
        briefing = generate_briefing(overall_score, risk_level, metrics, sb_summary)

    source_statuses = [
        SourceStatusItem(
            id=s.id or f"src_{i}",
            title=s.title,
            url=s.url,
            domain_type=s.domain_type,
            fetch_status=s.fetch_status,
            error_detail=s.error_detail,
        )
        for i, s in enumerate(sources, start=1)
    ]

    limitations = [
        "Similarity and citation patterns are investigative signals; they do not independently prove copying or falsity.",
        "Epistemic Independence Score reflects source-lineage diversity and sandbox checks, not a universal probability of truth.",
    ]
    failed_sources = [s for s in source_statuses if s.fetch_status in ("blocked_ssrf", "timeout", "http_error")]
    if failed_sources:
        limitations.append(
            f"{len(failed_sources)} source(s) could not be fetched ({', '.join(s.fetch_status for s in failed_sources)}); remaining sources were still analyzed."
        )
    if metrics.independent_primary_count == 0:
        limitations.append("No primary specification or official documentation anchor was found in the supplied sources.")

    return AnalyzeResponse(
        analysis_id=f"td_{secrets.token_hex(16)}",
        generated_at=datetime.now(timezone.utc).isoformat(),
        claims=claims,
        overall_independence_score=overall_score,
        echo_risk_level=risk_level,
        metrics=metrics,
        source_statuses=source_statuses,
        graph=graph,
        sandbox_results=sandbox_results,
        briefing=briefing,
        limitations=limitations,
        adaption_fingerprint_provider="adaption" if is_adaption_configured() else "local_shingle",
    )
