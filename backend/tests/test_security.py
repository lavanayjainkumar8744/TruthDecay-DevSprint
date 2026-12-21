import re
import pytest
from fastapi.testclient import TestClient

from app.main import app
from app.security import analyze_rate_limiter

pytestmark = pytest.mark.security
client = TestClient(app)


def test_security_headers_present():
    resp = client.get("/api/health")
    assert resp.status_code == 200
    assert resp.headers.get("X-Content-Type-Options") == "nosniff"
    assert resp.headers.get("X-Frame-Options") == "DENY"
    assert resp.headers.get("Referrer-Policy") == "strict-origin-when-cross-origin"
    assert resp.headers.get("Cache-Control") == "no-store"


def test_csprng_analysis_id_format():
    analyze_rate_limiter.reset()
    resp = client.post(
        "/api/analyze",
        json={
            "input_type": "text",
            "content": "Python HTTPStatus.TOO_MANY_REQUESTS == 429.",
            "run_sandbox": False,
            "include_briefing": False,
        },
    )
    assert resp.status_code == 200
    aid = resp.json()["analysis_id"]
    assert re.fullmatch(r"td_[0-9a-f]{32}", aid)


def test_payload_size_limit_returns_413():
    oversized = "A" * 270_000
    resp = client.post(
        "/api/analyze",
        content=oversized,
        headers={"Content-Type": "application/json"},
    )
    assert resp.status_code == 413


def test_malformed_payload_fails_closed():
    analyze_rate_limiter.reset()
    resp = client.post(
        "/api/analyze",
        json={"input_type": "text", "content": "ab"},
    )
    assert resp.status_code == 422


def test_rate_limiter_enforces_429():
    analyze_rate_limiter.reset()
    orig_max = analyze_rate_limiter.max_requests
    analyze_rate_limiter.max_requests = 2
    try:
        payload = {
            "input_type": "text",
            "content": "Python HTTPStatus.TOO_MANY_REQUESTS == 429.",
            "run_sandbox": False,
            "include_briefing": False,
        }
        assert client.post("/api/analyze", json=payload).status_code == 200
        assert client.post("/api/analyze", json=payload).status_code == 200
        blocked = client.post("/api/analyze", json=payload)
        assert blocked.status_code == 429
        assert "Retry-After" in blocked.headers
    finally:
        analyze_rate_limiter.max_requests = orig_max
        analyze_rate_limiter.reset()
