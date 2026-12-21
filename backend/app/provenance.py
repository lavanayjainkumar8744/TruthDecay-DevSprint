from __future__ import annotations

import hashlib
import re
from itertools import combinations

import networkx as nx

from .models import (
    ClaimVerdict,
    EchoRiskLevel,
    EdgeRelation,
    ExtractedClaim,
    GraphEdge,
    GraphMetrics,
    GraphNode,
    GraphNodeMetadata,
    NodeType,
    ProvenanceGraph,
    SandboxResult,
    SourceInput,
)

_TOKEN_RE = re.compile(r"[a-z0-9_\-]+")
_FLAG_SIGNAL_RE = re.compile(r"--[a-zA-Z0-9][a-zA-Z0-9\-_]{2,48}")
_PRIMARY_TYPES = {"primary_spec", "official_docs", "git_commit"}
_STOP_WORDS = {
    "the", "and", "for", "with", "that", "this", "from", "into", "using",
    "use", "are", "was", "were", "can", "will", "has", "have", "automatically",
}


def _tokenize(text: str) -> set[str]:
    tokens = _TOKEN_RE.findall(text.lower())
    return {t for t in tokens if len(t) > 2 and t not in _STOP_WORDS}


def _shingles(text: str, k: int = 2) -> set[str]:
    words = [t for t in _TOKEN_RE.findall(text.lower()) if len(t) > 2 and t not in _STOP_WORDS]
    if len(words) < k:
        return set(words)
    return {" ".join(words[i : i + k]) for i in range(len(words) - k + 1)}


def compute_fingerprint(text: str) -> str:
    """Deterministic epistemic similarity fingerprint."""
    normalized = " ".join(_TOKEN_RE.findall(text.lower()))
    digest = hashlib.sha256(normalized.encode("utf-8")).hexdigest()[:12]
    return f"fp_{digest}"


def compute_similarity(text_a: str, text_b: str) -> float:
    """Blended token Jaccard + bigram overlap similarity in [0.0, 1.0], boosted by shared CLI flags."""
    tok_a, tok_b = _tokenize(text_a), _tokenize(text_b)
    sh_a, sh_b = _shingles(text_a), _shingles(text_b)
    if not tok_a or not tok_b:
        return 0.0
    tok_sim = len(tok_a & tok_b) / len(tok_a | tok_b)
    sh_sim = (len(sh_a & sh_b) / len(sh_a | sh_b)) if (sh_a and sh_b) else 0.0
    flags_a = set(_FLAG_SIGNAL_RE.findall(text_a.lower()))
    flags_b = set(_FLAG_SIGNAL_RE.findall(text_b.lower()))
    shared_flag_boost = 0.30 if (flags_a & flags_b) else 0.0
    return round(min(1.0, 0.75 * tok_sim + 0.25 * sh_sim + shared_flag_boost), 3)


def build_provenance_analysis(
    raw_claims: list[dict[str, str | None]],
    sources: list[SourceInput],
    sandbox_results: list[SandboxResult],
) -> tuple[list[ExtractedClaim], int, EchoRiskLevel, GraphMetrics, ProvenanceGraph]:
    """Build directed Epistemic Provenance Graph, detect echo cycles, and score independence."""
    dg = nx.DiGraph()
    source_ids: list[str] = []
    title_to_id: dict[str, str] = {}

    for idx, src in enumerate(sources, start=1):
        sid = src.id or f"src_{idx}"
        source_ids.append(sid)
        title_to_id[src.title.lower()] = sid
        title_to_id[sid.lower()] = sid
        dg.add_node(sid, source=src)

    edges_raw: list[dict] = []
    edge_counter = 0

    # 1. Explicit citation edges
    for sid in source_ids:
        src: SourceInput = dg.nodes[sid]["source"]
        for target_ref in src.cites:
            target_id = title_to_id.get(target_ref.lower())
            if target_id and target_id != sid:
                edge_counter += 1
                dg.add_edge(sid, target_id, relation=EdgeRelation.CITES)
                sim = compute_similarity(src.excerpt, dg.nodes[target_id]["source"].excerpt)
                edges_raw.append(
                    {
                        "id": f"e_{edge_counter}",
                        "source": sid,
                        "target": target_id,
                        "relation": EdgeRelation.CITES,
                        "similarity": sim,
                        "is_inferred": False,
                        "basis": f"Observed citation link from {src.title[:32]} to {dg.nodes[target_id]['source'].title[:32]}",
                    }
                )

    # 2. Implicit paraphrase edges between non-primary sources with high textual overlap
    paraphrase_sims: list[float] = []
    for sid_a, sid_b in combinations(source_ids, 2):
        src_a: SourceInput = dg.nodes[sid_a]["source"]
        src_b: SourceInput = dg.nodes[sid_b]["source"]
        if src_a.domain_type in _PRIMARY_TYPES and src_b.domain_type in _PRIMARY_TYPES:
            continue
        if src_a.fetch_status in ("blocked_ssrf", "timeout", "http_error") or src_b.fetch_status in ("blocked_ssrf", "timeout", "http_error"):
            continue
        sim = compute_similarity(src_a.excerpt, src_b.excerpt)
        if sim >= 0.38:
            paraphrase_sims.append(sim)
            if not dg.has_edge(sid_a, sid_b) and not dg.has_edge(sid_b, sid_a):
                edge_counter += 1
                dg.add_edge(sid_a, sid_b, relation=EdgeRelation.PARAPHRASES)
                edges_raw.append(
                    {
                        "id": f"e_{edge_counter}",
                        "source": sid_a,
                        "target": sid_b,
                        "relation": EdgeRelation.PARAPHRASES,
                        "similarity": sim,
                        "is_inferred": True,
                        "basis": f"Inferred lexical/bigram similarity ({sim:.2f}); does not independently prove copying",
                    }
                )

    # 3. Cycle & echo-cluster detection
    cycles = list(nx.simple_cycles(dg))
    cycle_nodes: set[str] = set()
    cycle_edge_pairs: set[tuple[str, str]] = set()
    for cyc in cycles:
        for i, node_id in enumerate(cyc):
            cycle_nodes.add(node_id)
            next_id = cyc[(i + 1) % len(cyc)]
            cycle_edge_pairs.add((node_id, next_id))

    # Undirected connected components of high-similarity / cyclic non-primary nodes
    echo_graph = nx.Graph()
    for e in edges_raw:
        is_echo_edge = (
            e["relation"] == EdgeRelation.PARAPHRASES
            or (e["source"], e["target"]) in cycle_edge_pairs
            or (e["relation"] == EdgeRelation.CITES and e["similarity"] >= 0.35)
        )
        if is_echo_edge:
            s_type = dg.nodes[e["source"]]["source"].domain_type
            t_type = dg.nodes[e["target"]]["source"].domain_type
            if s_type not in _PRIMARY_TYPES and t_type not in _PRIMARY_TYPES:
                echo_graph.add_edge(e["source"], e["target"])

    echo_clusters = [comp for comp in nx.connected_components(echo_graph) if len(comp) >= 2]
    node_to_cluster: dict[str, str] = {}
    for c_idx, comp in enumerate(echo_clusters, start=1):
        cid = f"echo_{c_idx}"
        for nid in comp:
            node_to_cluster[nid] = cid

    # 4. Build GraphNode list
    nodes: list[GraphNode] = []
    primary_count = 0
    for sid in source_ids:
        src = dg.nodes[sid]["source"]
        is_primary = src.domain_type in _PRIMARY_TYPES
        in_echo = sid in cycle_nodes or sid in node_to_cluster

        if is_primary:
            node_type = NodeType.PRIMARY_ANCHOR
            trust_weight = 0.94
            tier = 0
            primary_count += 1
        elif in_echo:
            node_type = NodeType.AI_ECHO_CLUSTER
            trust_weight = 0.14 if sid in cycle_nodes else 0.24
            tier = 2
        elif src.domain_type in ("blog", "wiki"):
            node_type = NodeType.SECONDARY_DOC
            trust_weight = 0.45
            tier = 1
        else:
            node_type = NodeType.UNVERIFIED
            trust_weight = 0.28
            tier = 1

        nodes.append(
            GraphNode(
                id=sid,
                label=src.title[:48],
                node_type=node_type,
                trust_weight=trust_weight,
                similarity_fingerprint=compute_fingerprint(src.excerpt),
                cluster_id=node_to_cluster.get(sid),
                metadata=GraphNodeMetadata(
                    url=src.url,
                    excerpt=src.excerpt[:320],
                    domain_type=src.domain_type,
                    tier=tier,
                ),
            )
        )

    edges: list[GraphEdge] = [
        GraphEdge(
            id=e["id"],
            source=e["source"],
            target=e["target"],
            relation=e["relation"],
            similarity=e["similarity"],
            is_cycle_edge=(e["source"], e["target"]) in cycle_edge_pairs,
            is_inferred=e.get("is_inferred", False),
            basis=e.get("basis", "Observed citation or structural link"),
        )
        for e in edges_raw
    ]

    # 5. Attach GROUND_TRUTH_EXECUTION nodes from Micro-Sandbox
    sandbox_verified_any = False
    sandbox_refuted_any = False
    for idx, sb in enumerate(sandbox_results, start=1):
        sb_id = f"sandbox_{idx}"
        if sb.verified:
            sandbox_verified_any = True
        else:
            sandbox_refuted_any = True

        nodes.append(
            GraphNode(
                id=sb_id,
                label=f"Sandbox: {'PASS' if sb.verified else 'REFUTED'}",
                node_type=NodeType.GROUND_TRUTH_EXECUTION,
                trust_weight=1.0,
                similarity_fingerprint=compute_fingerprint(sb.stdout or sb.summary),
                cluster_id=None,
                metadata=GraphNodeMetadata(
                    excerpt=sb.summary,
                    stdout=sb.stdout,
                    stderr=sb.stderr,
                    exit_code=sb.exit_code,
                    command=sb.command_or_snippet,
                    tier=0,
                ),
            )
        )
        if source_ids:
            edge_counter += 1
            edges.append(
                GraphEdge(
                    id=f"e_{edge_counter}",
                    source=sb_id,
                    target=source_ids[0],
                    relation=EdgeRelation.VERIFIES if sb.verified else EdgeRelation.CONTRADICTS,
                    similarity=1.0 if sb.verified else 0.0,
                    is_cycle_edge=False,
                    is_inferred=False,
                    basis=f"Observed Micro-Sandbox execution ({sb.check_type}, exit_code={sb.exit_code})",
                )
            )

    # 6. Compute Epistemic Independence Score (0–100)
    total_sources = len(source_ids)
    avg_echo_sim = round(sum(paraphrase_sims) / len(paraphrase_sims), 3) if paraphrase_sims else 0.0

    score = 45
    score += min(35, primary_count * 22)
    if sandbox_verified_any:
        score += 20
    if sandbox_refuted_any:
        score -= 35
    score -= min(28, len(cycles) * 14)
    score -= min(22, len(echo_clusters) * 15)
    if avg_echo_sim > 0.65 and primary_count == 0:
        score -= 12
    if total_sources <= 1 and primary_count == 0 and not sandbox_verified_any:
        score -= 15

    overall_score = max(2, min(99, score))

    if sandbox_refuted_any or (len(cycles) > 0 and primary_count == 0) or overall_score < 25:
        risk_level = EchoRiskLevel.CRITICAL
    elif len(echo_clusters) > 0 or overall_score < 45:
        risk_level = EchoRiskLevel.HIGH
    elif primary_count == 0 or overall_score < 70:
        risk_level = EchoRiskLevel.MODERATE
    else:
        risk_level = EchoRiskLevel.LOW

    # 7. Map claims with verdicts
    extracted_claims: list[ExtractedClaim] = []
    for idx, rc in enumerate(raw_claims, start=1):
        cid = f"claim_{idx}"
        matching_sb = next((s for s in sandbox_results if s.claim_id == cid), None)
        if matching_sb is not None:
            verdict = ClaimVerdict.VERIFIED_BY_SANDBOX if matching_sb.verified else ClaimVerdict.REFUTED_BY_SANDBOX
        elif primary_count > 0 and len(cycles) == 0:
            verdict = ClaimVerdict.VERIFIED_PRIMARY
        elif len(cycles) > 0 or len(echo_clusters) > 0:
            verdict = ClaimVerdict.CIRCULAR_ECHO
        else:
            verdict = ClaimVerdict.UNVERIFIED

        extracted_claims.append(
            ExtractedClaim(
                id=cid,
                text=str(rc["text"]),
                claim_type=rc["claim_type"],  # type: ignore[arg-type]
                verdict=verdict,
                independence_score=overall_score,
                echo_risk_level=risk_level,
                target_symbol=rc.get("target_symbol"),
            )
        )

    metrics = GraphMetrics(
        total_sources=total_sources,
        independent_primary_count=primary_count,
        echo_cluster_count=len(echo_clusters),
        cycles_detected=len(cycles),
        avg_echo_similarity=avg_echo_sim,
    )
    return extracted_claims, overall_score, risk_level, metrics, ProvenanceGraph(nodes=nodes, edges=edges)
