"""Assert TEST_MODE=true is absent from production configs and /probe/run returns 403."""
from __future__ import annotations

import os
import sys
from pathlib import Path

from fastapi.testclient import TestClient

ROOT = Path(__file__).resolve().parent.parent
REPO_ROOT = ROOT.parent
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from app.main import app


def main() -> int:
    # 1. Check production config files do not enable TEST_MODE=true
    for rel in ("render.yaml", ".env.example"):
        p = REPO_ROOT / rel
        if p.exists():
            text = p.read_text(encoding="utf-8")
            if "TEST_MODE=true" in text or "TEST_MODE: true" in text:
                print(f"FAILED: TEST_MODE=true found in {rel}")
                return 1

    # 2. Verify /probe/run returns 403 when TEST_MODE is unset/false
    prev = os.environ.pop("TEST_MODE", None)
    try:
        client = TestClient(app)
        resp = client.post("/probe/run", json={"probe_id": "L-001"})
        if resp.status_code != 403:
            print(f"FAILED: expected 403 outside test mode, got {resp.status_code}")
            return 1
    finally:
        if prev is not None:
            os.environ["TEST_MODE"] = prev

    print("Security config assertion PASSED: TEST_MODE disabled in prod & /probe/run returns 403.")
    return 0


if __name__ == "__main__":
    sys.exit(main())
