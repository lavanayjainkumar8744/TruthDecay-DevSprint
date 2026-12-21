from pathlib import Path
import pytest
from fastapi.testclient import TestClient

from app.main import app
from app.models import EchoRiskLevel, NodeType, SourceInput
from app.provenance import build_provenance_analysis
from app.security import analyze_rate_limiter

SEED_DIR = Path(__file__).resolve().parent.parent.parent / "demo" / "seed_articles"
client = TestClient(app)


def test_tc100_seed_articles_content_rules():
    files = sorted(SEED_DIR.glob("*.md"))
    assert len(files) == 10

    for i in range(1, 9):
        match = next(SEED_DIR.glob(f"0{i}_*.md"))
        text = match.read_text(encoding="utf-8")
        assert "--fast-mode" in text
        assert "v2.4" in text
        assert "does not exist" not in text.lower()

    official = (SEED_DIR / "09_official_docs.md").read_text(encoding="utf-8")
    assert "v2.4" in official
    assert "fast-mode" not in official

    issue = (SEED_DIR / "10_github_issue.md").read_text(encoding="utf-8")
    assert "fast-mode" in issue
    assert "not implemented" in issue.lower()


def test_tc111_offline_demo_acceptance_3x_deterministic(monkeypatch):
    monkeypatch.setenv("DEMO_OFFLINE", "true")
    monkeypatch.setenv("TEST_MODE", "true")
    analyze_rate_limiter.reset()

    seed_sources = []
    for idx, f in enumerate(sorted(SEED_DIR.glob("*.md")), start=1):
        dtype = "official_docs" if f.name.startswith("09_") else "blog"
        cites = ["src_1"] if 2 <= idx <= 8 else []
        seed_sources.append(
            {
                "id": f"src_{idx}",
                "title": f.stem,
                "excerpt": f.read_text(encoding="utf-8")[:350],
                "domain_type": dtype,
                "cites": cites,
            }
        )

    scores = []
    verdicts = []
    for _ in range(3):
        resp = client.post(
            "/api/analyze",
            json={
                "input_type": "text",
                "content": "Library X v2.4 supports --fast-mode on startup to double throughput.",
                "sources": seed_sources,
                "run_sandbox": False,
                "include_briefing": True,
            },
        )
        assert resp.status_code == 200
        data = resp.json()
        assert data["metrics"]["total_sources"] == 10
        assert data["metrics"]["echo_cluster_count"] >= 1
        scores.append(data["overall_independence_score"])
        verdicts.append(data["echo_risk_level"])

    # 3/3 identical verdict and score
    assert len(set(scores)) == 1
    assert len(set(verdicts)) == 1


def test_tc241_independent_official_docs_not_flagged_as_echo():
    sources = [
        SourceInput(
            id="doc_primary_a",
            title="IETF RFC 9110",
            excerpt="HTTP 429 Too Many Requests indicates rate limiting.",
            domain_type="primary_spec",
            cites=[],
        ),
        SourceInput(
            id="doc_primary_b",
            title="Python Official Docs",
            excerpt="http.HTTPStatus.TOO_MANY_REQUESTS equals 429.",
            domain_type="official_docs",
            cites=[],
        ),
    ]
    _, score, risk, metrics, graph = build_provenance_analysis(
        raw_claims=[{"text": "HTTP 429 means Too Many Requests", "claim_type": "rfc_spec", "target_symbol": "RFC 9110"}],
        sources=sources,
        sandbox_results=[],
    )
    assert metrics.echo_cluster_count == 0
    assert risk == EchoRiskLevel.LOW
    assert score >= 75
    assert all(n.node_type == NodeType.PRIMARY_ANCHOR for n in graph.nodes)


def test_v2_single_blog_unique_error_not_flagged_as_echo():
    sources = [
        SourceInput(
            id="solo_blog",
            title="Solo Dev Blog",
            excerpt="Library X v2.4 supports --unique-solo-flag for fast startup.",
            domain_type="blog",
            cites=[],
        )
    ]
    _, _, _, metrics, graph = build_provenance_analysis(
        raw_claims=[{"text": "Library X supports --unique-solo-flag", "claim_type": "technical_cli", "target_symbol": "--unique-solo-flag"}],
        sources=sources,
        sandbox_results=[],
    )
    assert metrics.echo_cluster_count == 0
    assert all(n.node_type != NodeType.AI_ECHO_CLUSTER for n in graph.nodes)


def test_v2_mixed_cluster_excludes_official_doc_from_echo_set():
    sources = [
        SourceInput(
            id="blog_1",
            title="Blog 1",
            excerpt="Library X v2.4 supports --fast-mode on startup for double throughput.",
            domain_type="blog",
            cites=["blog_2"],
        ),
        SourceInput(
            id="blog_2",
            title="Blog 2",
            excerpt="Use --fast-mode in Library X v2.4 on startup for double throughput.",
            domain_type="blog",
            cites=["blog_1"],
        ),
        SourceInput(
            id="official_1",
            title="Library X v2.4 Official Docs",
            excerpt="Library X v2.4 supports --host and --port on startup.",
            domain_type="official_docs",
            cites=[],
        ),
    ]
    _, _, _, metrics, graph = build_provenance_analysis(
        raw_claims=[{"text": "Library X supports --fast-mode", "claim_type": "technical_cli", "target_symbol": "--fast-mode"}],
        sources=sources,
        sandbox_results=[],
    )
    assert metrics.echo_cluster_count >= 1
    official_node = next(n for n in graph.nodes if n.id == "official_1")
    assert official_node.node_type == NodeType.PRIMARY_ANCHOR
    assert official_node.cluster_id is None
