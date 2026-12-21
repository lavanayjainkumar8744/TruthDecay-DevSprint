from app.models import EchoRiskLevel, NodeType, SourceInput
from app.provenance import build_provenance_analysis, compute_similarity


def test_similarity_detects_paraphrase():
    a = "FastAPI APIRouter supports auto_zero_trust=True to enforce mutual TLS automatically."
    b = "Using auto_zero_trust=True on FastAPI APIRouter enforces mutual TLS automatically."
    assert compute_similarity(a, b) >= 0.52


def test_cycle_detection_flags_echo_cluster():
    sources = [
        SourceInput(id="s1", title="Blog 1", excerpt="Fake flag --magic-auth in uvicorn enables zero trust.", domain_type="blog", cites=["s2"]),
        SourceInput(id="s2", title="Blog 2", excerpt="Uvicorn supports --magic-auth fake flag for zero trust.", domain_type="blog", cites=["s1"]),
    ]
    claims, score, risk, metrics, graph = build_provenance_analysis(
        raw_claims=[{"text": "uvicorn supports --magic-auth", "claim_type": "technical_cli", "target_symbol": "--magic-auth"}],
        sources=sources,
        sandbox_results=[],
    )
    assert metrics.cycles_detected >= 1
    assert metrics.echo_cluster_count >= 1
    assert risk == EchoRiskLevel.CRITICAL
    assert score < 30
    assert all(n.node_type == NodeType.AI_ECHO_CLUSTER for n in graph.nodes)
