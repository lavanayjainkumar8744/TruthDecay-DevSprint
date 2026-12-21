import os
import pytest
from fastapi.testclient import TestClient

from app.limit_handlers import load_limits
from app.main import app
from tests.demo_probe.runner import run_all
from tests.demo_probe.scenarios import SCENARIOS

client = TestClient(app)


def test_probe_endpoint_403_outside_test_mode(monkeypatch):
    monkeypatch.delenv("TEST_MODE", raising=False)
    resp = client.post("/probe/run", json={"probe_id": "L-001"})
    assert resp.status_code == 403


@pytest.mark.probe
def test_all_16_limit_scenarios_pass():
    report = run_all()
    assert report["total"] == 16
    assert report["passed"] == 16, f"Failed scenarios: {[r for r in report['results'] if not r['passed']]}"


def test_limits_yaml_core_keys_present():
    limits = load_limits()
    scenario_keys = {s["limit_key"] for s in SCENARIOS}
    for key in scenario_keys:
        assert key in limits
