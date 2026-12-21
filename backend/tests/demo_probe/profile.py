"""Demo Probe account profile."""
from dataclasses import dataclass


@dataclass(frozen=True)
class ProbeAccount:
    email: str = "demo-probe@truthdecay.test"
    role: str = "probe"
    llm_key: str = "probe-mock-key"
    elevenlabs_key: str = "probe-mock-key"
    github_token: str = ""
    max_concurrent_runs: int = 3
    offline: bool = True


PROBE = ProbeAccount()
