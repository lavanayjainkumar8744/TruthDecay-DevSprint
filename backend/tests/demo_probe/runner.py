from __future__ import annotations

import json
import os
import sys
import time
import uuid
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

from fastapi.testclient import TestClient

from app.main import app
from tests.demo_probe.profile import PROBE
from tests.demo_probe.scenarios import SCENARIOS

REPORTS_DIR = Path(__file__).resolve().parent.parent.parent / "reports"


def run_one(client: TestClient, scenario: dict[str, Any]) -> dict[str, Any]:
    start = time.perf_counter()
    resp = client.post("/probe/run", json=scenario["payload"])
    elapsed = round(time.perf_counter() - start, 3)

    try:
        body = resp.json()
    except Exception:
        body = {"raw": resp.text[:300]}

    status_ok = resp.status_code == scenario["expect_status"]
    check_ok = bool(scenario["check"](body)) if isinstance(body, dict) else False
    passed = status_ok and check_ok

    return {
        "id": scenario["id"],
        "title": scenario["title"],
        "limit_key": scenario["limit_key"],
        "expected": scenario["expected_desc"],
        "http_status": resp.status_code,
        "elapsed": elapsed,
        "observed": body,
        "passed": passed,
        "what_broke": None if passed else f"Expected HTTP {scenario['expect_status']} ({scenario['expected_desc']}), got HTTP {resp.status_code}",
        "where_to_fix": None if passed else f"Check handler for {scenario['limit_key']} in backend/app/limit_handlers.py",
    }


def _write_markdown(report: dict[str, Any]) -> None:
    lines = [
        f"# TruthDecay Demo Probe Report ({report['run_id']})",
        "",
        f"- **Timestamp (UTC):** {report['timestamp']}",
        f"- **Account:** `{report['account']}`",
        f"- **Result:** {report['passed']}/{report['total']} passed",
        "",
    ]
    failures = [r for r in report["results"] if not r["passed"]]
    if failures:
        lines.append("## Failures (fix these first)")
        for r in failures:
            lines.extend(
                [
                    f"### {r['id']} — {r['title']}",
                    f"- **Limit:** `{r['limit_key']}` — expected `{r['expected']}`",
                    f"- **WHAT BROKE:** {r['what_broke']}",
                    f"- **WHERE TO FIX:** {r['where_to_fix']}",
                    f"- **Observed:** `{json.dumps(r['observed'])}`",
                    "",
                ]
            )
    else:
        lines.append("## All 16 Limit Scenarios Passed")
        for r in report["results"]:
            lines.append(f"- **{r['id']}** (`{r['limit_key']}`): PASS (HTTP {r['http_status']}, {r['elapsed']}s)")

    (REPORTS_DIR / f"probe_{report['run_id']}.md").write_text("\n".join(lines), encoding="utf-8")


def run_all() -> dict[str, Any]:
    os.environ["TEST_MODE"] = "true"
    os.environ["DEMO_OFFLINE"] = "true"
    REPORTS_DIR.mkdir(parents=True, exist_ok=True)

    client = TestClient(app)
    run_id = uuid.uuid4().hex[:8]
    ts = datetime.now(timezone.utc).isoformat()
    results = [run_one(client, s) for s in SCENARIOS]

    report = {
        "run_id": run_id,
        "timestamp": ts,
        "account": PROBE.email,
        "total": len(results),
        "passed": sum(1 for r in results if r["passed"]),
        "failed": sum(1 for r in results if not r["passed"]),
        "results": results,
    }
    (REPORTS_DIR / f"probe_{run_id}.json").write_text(json.dumps(report, indent=2), encoding="utf-8")
    _write_markdown(report)
    return report


if __name__ == "__main__":
    summary = run_all()
    print(f"Probe complete: {summary['passed']}/{summary['total']} passed.")
    if summary["failed"] > 0:
        sys.exit(1)
