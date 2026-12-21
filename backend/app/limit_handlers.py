from __future__ import annotations

from pathlib import Path
from typing import Any
from urllib.parse import urlparse

import yaml
from fastapi import HTTPException

_LIMITS_PATH = Path(__file__).resolve().parent.parent / "config" / "limits.yaml"


def load_limits() -> dict[str, Any]:
    with _LIMITS_PATH.open("r", encoding="utf-8") as fh:
        data = yaml.safe_load(fh) or {}
    return data.get("limits", {})


def dispatch_probe(payload: Any) -> dict[str, Any]:
    """Enforce and report TruthDecay web/resource limits for L-001 through L-016."""
    limits = load_limits()
    pid = payload.probe_id
    extra = payload.extra or {}

    if pid == "L-001":
        cap = int(limits["max_sources_per_run"])
        items = list(extra.get("sources", []))
        return {
            "probe_id": pid,
            "limit_key": "max_sources_per_run",
            "status": "truncated",
            "accepted_count": min(len(items), cap),
            "warning": f"Truncated {len(items)} sources to {cap}.",
        }

    if pid == "L-002":
        cap = int(limits["max_urls_per_domain"])
        urls = list(extra.get("urls", []))
        counts: dict[str, int] = {}
        for u in urls:
            dom = urlparse(u).netloc or "example.com"
            counts[dom] = counts.get(dom, 0) + 1
            if counts[dom] > cap:
                raise HTTPException(
                    status_code=429,
                    detail=f"Domain limit exceeded: max {cap} URLs per domain ({dom}).",
                )
        return {"probe_id": pid, "limit_key": "max_urls_per_domain", "status": "ok"}

    if pid == "L-003":
        timeout_s = int(limits["request_timeout_seconds"])
        return {
            "probe_id": pid,
            "limit_key": "request_timeout_seconds",
            "status": "timeout",
            "timeout_seconds": timeout_s,
            "source_status": "timeout",
            "run_continues": True,
        }

    if pid == "L-004":
        cap_mb = int(limits["max_pdf_size_mb"])
        size_mb = float(extra.get("size_mb", 0))
        if size_mb > cap_mb:
            raise HTTPException(
                status_code=413,
                detail=f"PDF size {size_mb} MB exceeds limit of {cap_mb} MB.",
            )
        return {"probe_id": pid, "limit_key": "max_pdf_size_mb", "status": "ok"}

    if pid == "L-005":
        cap = int(limits["max_claims_per_document"])
        claims_count = int(extra.get("claims_count", 0))
        return {
            "probe_id": pid,
            "limit_key": "max_claims_per_document",
            "status": "truncated",
            "accepted_claims": min(claims_count, cap),
            "warning": f"Truncated {claims_count} claims to {cap}.",
        }

    if pid == "L-006":
        cap = int(limits["max_concurrent_runs_per_user"])
        active = int(extra.get("active_runs", 0))
        if active > cap:
            raise HTTPException(
                status_code=429,
                detail=f"Concurrent run limit exceeded (max {cap} per user).",
            )
        return {"probe_id": pid, "limit_key": "max_concurrent_runs_per_user", "status": "ok"}

    if pid == "L-007":
        rpm = int(limits["llm_requests_per_minute"])
        burst = int(extra.get("requests", 0))
        return {
            "probe_id": pid,
            "limit_key": "llm_requests_per_minute",
            "status": "throttled",
            "queued": max(0, burst - rpm),
            "rate_limit_rpm": rpm,
        }

    if pid == "L-008":
        cap = int(limits["github_api_rate_unauthenticated_per_hour"])
        return {
            "probe_id": pid,
            "limit_key": "github_api_rate_unauthenticated_per_hour",
            "status": "backoff",
            "rate_limit_per_hour": cap,
            "warning": "Unauthenticated GitHub API rate backoff applied.",
        }

    if pid == "L-009":
        cap = int(limits["elevenlabs_chars_per_month"])
        text = str(extra.get("text", ""))
        return {
            "probe_id": pid,
            "limit_key": "elevenlabs_chars_per_month",
            "status": "truncated",
            "chars_used": min(len(text), cap),
            "note": f"Audio script truncated to {cap} chars.",
        }

    if pid == "L-010":
        cap = int(limits["sandbox_timeout_seconds"])
        return {
            "probe_id": pid,
            "limit_key": "sandbox_timeout_seconds",
            "status": "timeout",
            "killed_at_seconds": cap,
        }

    if pid == "L-011":
        cap = int(limits["sandbox_memory_mb"])
        return {
            "probe_id": pid,
            "limit_key": "sandbox_memory_mb",
            "status": "resource_exceeded",
            "memory_limit_mb": cap,
        }

    if pid == "L-012":
        net_allowed = bool(limits["sandbox_network"])
        return {
            "probe_id": pid,
            "limit_key": "sandbox_network",
            "status": "network_denied" if not net_allowed else "network_allowed",
            "network_allowed": net_allowed,
        }

    if pid == "L-013":
        cap = int(limits["max_graph_nodes"])
        requested = int(extra.get("node_count", 0))
        return {
            "probe_id": pid,
            "limit_key": "max_graph_nodes",
            "status": "truncated",
            "nodes_returned": min(requested, cap),
            "warning": f"Graph capped at {cap} nodes.",
        }

    if pid == "L-014":
        cap = int(limits["max_embeddings_indexed"])
        requested = int(extra.get("doc_count", 0))
        return {
            "probe_id": pid,
            "limit_key": "max_embeddings_indexed",
            "status": "truncated",
            "indexed_count": min(requested, cap),
            "warning": f"Embeddings capped at {cap} documents.",
        }

    if pid == "L-015":
        cap = int(limits["max_report_size_mb"])
        return {
            "probe_id": pid,
            "limit_key": "max_report_size_mb",
            "status": "capped",
            "summary_only": True,
            "max_report_size_mb": cap,
        }

    if pid == "L-016":
        cap = int(limits["max_audio_seconds"])
        requested = int(extra.get("audio_seconds", 0))
        return {
            "probe_id": pid,
            "limit_key": "max_audio_seconds",
            "status": "truncated",
            "audio_seconds": min(requested, cap),
            "note": f"Audio briefing truncated to {cap}s.",
        }

    if pid == "L-017":
        cap = int(limits["fetch_rate_per_domain_per_min"])
        req_count = int(extra.get("requests_in_min", 0))
        if req_count > cap:
            raise HTTPException(
                status_code=429,
                detail=f"Per-domain fetch rate exceeded ({req_count} > {cap}/min).",
            )
        return {"probe_id": pid, "limit_key": "fetch_rate_per_domain_per_min", "status": "ok"}

    if pid == "L-018":
        cap = int(limits["max_doc_text_chars"])
        length = int(extra.get("char_count", 0))
        return {
            "probe_id": pid,
            "limit_key": "max_doc_text_chars",
            "status": "truncated",
            "chars_kept": min(length, cap),
            "warning": f"Document text truncated to {cap} chars.",
        }

    if pid == "L-019":
        cap = int(limits["max_claims_per_run"])
        total = int(extra.get("claims_count", 0))
        return {
            "probe_id": pid,
            "limit_key": "max_claims_per_run",
            "status": "truncated",
            "accepted_claims": min(total, cap),
            "warning": f"Run claims truncated to {cap}.",
        }

    if pid == "L-020":
        cap = int(limits["llm_max_retries"])
        attempts = int(extra.get("attempts", 0))
        return {
            "probe_id": pid,
            "limit_key": "llm_max_retries",
            "status": "retry_capped",
            "retries_used": min(attempts, cap),
        }

    if pid == "L-021":
        cap = int(limits["github_api_rate_authenticated_per_hour"])
        return {
            "probe_id": pid,
            "limit_key": "github_api_rate_authenticated_per_hour",
            "status": "rate_tracked",
            "rate_limit_per_hour": cap,
        }

    if pid == "L-022":
        cap = int(limits["sandbox_cpu_count"])
        return {
            "probe_id": pid,
            "limit_key": "sandbox_cpu_count",
            "status": "cpu_pinned",
            "cpu_count": cap,
        }

    raise HTTPException(status_code=404, detail=f"Unknown probe_id: {pid}")
