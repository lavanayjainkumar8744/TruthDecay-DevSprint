from __future__ import annotations

from .models import DemoScenario, InputType, SourceInput

DEMO_SCENARIOS: list[DemoScenario] = [
    DemoScenario(
        id="circular-echo-chamber",
        title="Circular AI Blog Echo-Chamber",
        subtitle="5 AI-rewritten dev blogs citing each other in a loop with zero primary docs",
        category="Echo Loop",
        input_type=InputType.MARKDOWN,
        content=(
            "FastAPI's APIRouter supports the `auto_zero_trust=True` parameter to automatically "
            "enforce mutual TLS across microservices without extra middleware."
        ),
        sources=[
            SourceInput(
                id="blog_alpha",
                url="https://ai-dev-digest.example/fastapi-zero-trust",
                title="AI Dev Digest: FastAPI Zero Trust",
                excerpt="FastAPI APIRouter supports the auto_zero_trust=True parameter to automatically enforce mutual TLS across microservices without extra middleware.",
                domain_type="blog",
                cites=["blog_beta"],
            ),
            SourceInput(
                id="blog_beta",
                url="https://cloud-snippets.example/router-mtls",
                title="Cloud Snippets: Router mTLS",
                excerpt="Using auto_zero_trust=True on FastAPI APIRouter automatically enforces mutual TLS across microservices with zero extra middleware.",
                domain_type="blog",
                cites=["blog_gamma"],
            ),
            SourceInput(
                id="blog_gamma",
                url="https://llm-weekly.example/zero-trust-api",
                title="LLM Weekly: Zero Trust API",
                excerpt="FastAPI APIRouter provides auto_zero_trust=True to enforce mutual TLS automatically across microservices without middleware.",
                domain_type="blog",
                cites=["blog_alpha"],
            ),
            SourceInput(
                id="wiki_mirror",
                url="https://wiki-notes.example/fastapi-flags",
                title="Community Wiki Mirror",
                excerpt="According to recent guides, FastAPI APIRouter supports auto_zero_trust=True for automatic mutual TLS across microservices.",
                domain_type="wiki",
                cites=["blog_beta"],
            ),
        ],
    ),
    DemoScenario(
        id="hallucinated-flag-sandbox",
        title="Hallucinated CLI Flag Caught by Sandbox",
        subtitle="Micro-Sandbox runs `uvicorn --help` to refute a fabricated security flag",
        category="Sandbox Refutation",
        input_type=InputType.TEXT,
        content=(
            "In production, run `uvicorn app.main:app --zero-trust-auto` to enable built-in "
            "hardware-backed token verification in Uvicorn."
        ),
        sources=[
            SourceInput(
                id="sec_blog_1",
                url="https://sec-copilot.example/uvicorn-hardening",
                title="SecCopilot Blog: Uvicorn Hardening",
                excerpt="In production, run uvicorn app.main:app --zero-trust-auto to enable built-in hardware-backed token verification in Uvicorn.",
                domain_type="blog",
                cites=["sec_blog_2"],
            ),
            SourceInput(
                id="sec_blog_2",
                url="https://devops-ai.example/uvicorn-flags",
                title="DevOps AI: Uvicorn Flags",
                excerpt="Run uvicorn app.main:app --zero-trust-auto in production to enable built-in hardware-backed token verification.",
                domain_type="blog",
                cites=["sec_blog_1"],
            ),
        ],
    ),
    DemoScenario(
        id="verified-primary-rfc",
        title="Verified Primary RFC Ground-Truth",
        subtitle="Independent RFC 6585 + Python docs + live Micro-Sandbox execution proof",
        category="Primary Ground-Truth",
        input_type=InputType.TEXT,
        content=(
            "RFC 6585 specifies HTTP 429 Too Many Requests for rate limiting, and Python's "
            "standard library confirms HTTPStatus.TOO_MANY_REQUESTS == 429."
        ),
        sources=[
            SourceInput(
                id="rfc_6585",
                url="https://www.rfc-editor.org/rfc/rfc6585",
                title="IETF RFC 6585: Additional HTTP Status Codes",
                excerpt='The 429 status code indicates that the user has sent too many requests in a given amount of time ("rate limiting").',
                domain_type="primary_spec",
                cites=[],
            ),
            SourceInput(
                id="python_docs",
                url="https://docs.python.org/3/library/http.html",
                title="Python 3 Official Docs: http.HTTPStatus",
                excerpt="The http.HTTPStatus enum defines standard HTTP status codes such as TOO_MANY_REQUESTS (429).",
                domain_type="official_docs",
                cites=["rfc_6585"],
            ),
        ],
    ),
]
