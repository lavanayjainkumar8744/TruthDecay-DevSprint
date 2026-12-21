from __future__ import annotations

import base64
import os

import httpx

from .models import BriefingResult, EchoRiskLevel, GraphMetrics


def is_adaption_configured() -> bool:
    return bool(os.getenv("ADAPTION_API_KEY", "").strip())


def is_elevenlabs_configured() -> bool:
    return bool(os.getenv("ELEVENLABS_API_KEY", "").strip())


def build_briefing_script(
    score: int,
    risk_level: EchoRiskLevel,
    metrics: GraphMetrics,
    sandbox_summary: str | None = None,
) -> str:
    """Generate a concise ~20-second spoken epistemic risk briefing."""
    base = (
        f"TruthDecay Epistemic Briefing. Independence Score is {score} out of 100, "
        f"with an Echo-Loop Risk Level of {risk_level.value}. "
        f"Across {metrics.total_sources} analyzed sources, we found {metrics.independent_primary_count} "
        f"independent primary anchors, {metrics.echo_cluster_count} circular echo clusters, "
        f"and {metrics.cycles_detected} citation cycles."
    )
    if sandbox_summary:
        base += f" Micro-Sandbox check: {sandbox_summary}"
    return base


def generate_briefing(
    score: int,
    risk_level: EchoRiskLevel,
    metrics: GraphMetrics,
    sandbox_summary: str | None = None,
) -> BriefingResult:
    """Generate spoken briefing via ElevenLabs if configured, else graceful local fallback."""
    script = build_briefing_script(score, risk_level, metrics, sandbox_summary)
    api_key = os.getenv("ELEVENLABS_API_KEY", "").strip()
    if not api_key:
        return BriefingResult(script=script, audio_base64=None, provider="local_fallback")

    voice_id = os.getenv("ELEVENLABS_VOICE_ID", "21m00Tcm4TlvDq8ikWAM").strip()
    url = f"https://api.elevenlabs.io/v1/text-to-speech/{voice_id}"
    headers = {
        "xi-api-key": api_key,
        "Content-Type": "application/json",
        "Accept": "audio/mpeg",
    }
    payload = {
        "text": script,
        "model_id": "eleven_monolingual_v1",
    }
    try:
        with httpx.Client(timeout=10.0) as client:
            resp = client.post(url, json=payload, headers=headers)
            resp.raise_for_status()
            encoded = base64.b64encode(resp.content).decode("ascii")
            return BriefingResult(script=script, audio_base64=encoded, provider="elevenlabs")
    except Exception:
        return BriefingResult(script=script, audio_base64=None, provider="local_fallback")
