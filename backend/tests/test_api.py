from fastapi.testclient import TestClient

from app.main import app
from app.models import ClaimVerdict, EchoRiskLevel

client = TestClient(app)


def test_health_endpoint():
    resp = client.get("/api/health")
    assert resp.status_code == 200
    data = resp.json()
    assert data["status"] == "ok"
    assert "capabilities" not in data


def test_scenarios_endpoint_returns_three():
    resp = client.get("/api/scenarios")
    assert resp.status_code == 200
    scenarios = resp.json()["scenarios"]
    assert len(scenarios) == 3
    ids = {s["id"] for s in scenarios}
    assert ids == {"circular-echo-chamber", "hallucinated-flag-sandbox", "verified-primary-rfc"}


def test_analyze_circular_echo_scenario():
    scenarios = client.get("/api/scenarios").json()["scenarios"]
    echo = next(s for s in scenarios if s["id"] == "circular-echo-chamber")
    resp = client.post(
        "/api/analyze",
        json={
            "input_type": echo["input_type"],
            "content": echo["content"],
            "sources": echo["sources"],
            "run_sandbox": True,
            "include_briefing": True,
        },
    )
    assert resp.status_code == 200
    data = resp.json()
    assert data["echo_risk_level"] == EchoRiskLevel.CRITICAL.value
    assert data["metrics"]["cycles_detected"] >= 1
    assert data["overall_independence_score"] < 35
    assert data["briefing"] is not None


def test_analyze_verified_rfc_scenario():
    scenarios = client.get("/api/scenarios").json()["scenarios"]
    rfc = next(s for s in scenarios if s["id"] == "verified-primary-rfc")
    resp = client.post(
        "/api/analyze",
        json={
            "input_type": rfc["input_type"],
            "content": rfc["content"],
            "sources": rfc["sources"],
            "run_sandbox": True,
            "include_briefing": False,
        },
    )
    assert resp.status_code == 200
    data = resp.json()
    assert data["echo_risk_level"] == EchoRiskLevel.LOW.value
    assert data["overall_independence_score"] >= 80
    assert any(c["verdict"] == ClaimVerdict.VERIFIED_BY_SANDBOX.value for c in data["claims"])


def test_ssrf_blocks_localhost_url():
    resp = client.post(
        "/api/analyze",
        json={
            "input_type": "url",
            "content": "http://127.0.0.1:8000/api/health",
            "run_sandbox": False,
            "include_briefing": False,
        },
    )
    assert resp.status_code == 400
    assert "Blocked unsafe or private URL" in resp.json()["detail"]


def test_multi_url_partial_failure_does_not_crash():
    resp = client.post(
        "/api/analyze",
        json={
            "input_type": "text",
            "content": "Python HTTPStatus.TOO_MANY_REQUESTS == 429.",
            "urls": ["http://127.0.0.1:8000/secret", "http://192.168.1.1/admin"],
            "run_sandbox": True,
            "include_briefing": False,
        },
    )
    assert resp.status_code == 200
    data = resp.json()
    assert len(data["source_statuses"]) == 2
    assert all(s["fetch_status"] == "blocked_ssrf" for s in data["source_statuses"])
    assert len(data["limitations"]) >= 2
    assert data["generated_at"]

