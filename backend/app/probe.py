from __future__ import annotations

import os
from typing import Any

from fastapi import APIRouter, HTTPException
from pydantic import BaseModel, Field

from .limit_handlers import dispatch_probe

router = APIRouter(tags=["Probe"])


class ProbePayload(BaseModel):
    probe_id: str
    action: str | None = None
    input_type: str | None = None
    input: str | None = None
    extra: dict[str, Any] = Field(default_factory=dict)


@router.post("/probe/run")
def probe_run(payload: ProbePayload) -> dict[str, Any]:
    """Test-only endpoint. Rejects all calls when TEST_MODE!=true."""
    if os.getenv("TEST_MODE") != "true":
        raise HTTPException(status_code=403, detail="probe endpoint disabled")
    return dispatch_probe(payload)
