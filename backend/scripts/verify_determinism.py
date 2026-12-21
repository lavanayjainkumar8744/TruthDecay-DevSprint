"""Verify 3x offline Demo Probe determinism via SHA-256 artifact equality (TC-111)."""
from __future__ import annotations

import hashlib
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from tests.demo_probe.runner import REPORTS_DIR, run_all


def _canonical_hash(report: dict) -> str:
    cleaned = {
        "account": report["account"],
        "total": report["total"],
        "passed": report["passed"],
        "failed": report["failed"],
        "results": [
            {k: v for k, v in r.items() if k != "elapsed"}
            for r in report["results"]
        ],
    }
    blob = json.dumps(cleaned, sort_keys=True, separators=(",", ":")).encode("utf-8")
    return hashlib.sha256(blob).hexdigest()


def main() -> int:
    hashes: list[str] = []
    for idx in range(1, 4):
        report = run_all()
        if report["failed"] != 0:
            print(f"Determinism check aborted: run {idx} had {report['failed']} failure(s).")
            return 1
        hashes.append(_canonical_hash(report))

    REPORTS_DIR.mkdir(parents=True, exist_ok=True)
    out_file = REPORTS_DIR / "determinism_hashes.txt"
    out_file.write_text(
        "\n".join(f"run_{i}: {h}" for i, h in enumerate(hashes, start=1)) + "\n",
        encoding="utf-8",
    )

    if len(set(hashes)) != 1:
        print(f"Determinism FAILED: hashes differ -> {hashes}")
        return 1

    print(f"Determinism PASSED (3/3 identical SHA-256): {hashes[0]}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
