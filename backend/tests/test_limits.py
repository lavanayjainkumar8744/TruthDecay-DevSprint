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
def test_all_22_limit_scenarios_pass():
    report = run_all()
    assert report["total"] == 22
    assert report["passed"] == 22, f"Failed scenarios: {[r for r in report['results'] if not r['passed']]}"


def test_limits_yaml_all_22_keys_covered():
    limits = load_limits()
    scenario_keys = {s["limit_key"] for s in SCENARIOS}
    assert len(limits) == 22
    assert set(limits.keys()) == scenario_keys
