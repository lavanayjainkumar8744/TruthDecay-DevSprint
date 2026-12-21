from __future__ import annotations

from enum import Enum
from typing import Any, Literal
from pydantic import BaseModel, Field


class InputType(str, Enum):
    TEXT = "text"
    MARKDOWN = "markdown"
    URL = "url"


class NodeType(str, Enum):
    PRIMARY_ANCHOR = "PRIMARY_ANCHOR"
    SECONDARY_DOC = "SECONDARY_DOC"
    AI_ECHO_CLUSTER = "AI_ECHO_CLUSTER"
    UNVERIFIED = "UNVERIFIED"
    GROUND_TRUTH_EXECUTION = "GROUND_TRUTH_EXECUTION"


class EdgeRelation(str, Enum):
    CITES = "CITES"
    PARAPHRASES = "PARAPHRASES"
    CONTRADICTS = "CONTRADICTS"
    VERIFIES = "VERIFIES"


class EchoRiskLevel(str, Enum):
    LOW = "LOW"
    MODERATE = "MODERATE"
    HIGH = "HIGH"
    CRITICAL = "CRITICAL"


class ClaimVerdict(str, Enum):
    VERIFIED_PRIMARY = "VERIFIED_PRIMARY"
    VERIFIED_BY_SANDBOX = "VERIFIED_BY_SANDBOX"
    REFUTED_BY_SANDBOX = "REFUTED_BY_SANDBOX"
    CIRCULAR_ECHO = "CIRCULAR_ECHO"
    UNVERIFIED = "UNVERIFIED"


class SourceInput(BaseModel):
    id: str | None = None
    url: str | None = None
    title: str
    excerpt: str
    domain_type: Literal["primary_spec", "official_docs", "git_commit", "blog", "wiki", "unknown"] = "unknown"
    cites: list[str] = Field(default_factory=list, description="IDs or titles of sources this source cites")
    fetch_status: Literal["ok", "inline", "blocked_ssrf", "timeout", "http_error", "low_text"] = "inline"
    error_detail: str | None = None


class AnalyzeRequest(BaseModel):
    input_type: InputType = InputType.TEXT
    content: str = Field(..., min_length=3, max_length=20000, description="URL, Markdown doc, or raw technical claim")
    urls: list[str] = Field(default_factory=list, max_length=10, description="Optional list of 1-10 URLs to fetch and compare")
    sources: list[SourceInput] = Field(default_factory=list, description="Optional explicit sources; auto-extracted if omitted")
    run_sandbox: bool = True
    include_briefing: bool = True


class ExtractedClaim(BaseModel):
    id: str
    text: str
    claim_type: Literal["technical_cli", "python_code", "rfc_spec", "general"]
    verdict: ClaimVerdict
    independence_score: int = Field(ge=0, le=100)
    echo_risk_level: EchoRiskLevel
    target_symbol: str | None = None


class GraphNodeMetadata(BaseModel):
    url: str | None = None
    excerpt: str | None = None
    domain_type: str | None = None
    stdout: str | None = None
    stderr: str | None = None
    exit_code: int | None = None
    command: str | None = None
    tier: int = 0


class GraphNode(BaseModel):
    id: str
    label: str
    node_type: NodeType
    trust_weight: float = Field(ge=0.0, le=1.0)
    similarity_fingerprint: str
    cluster_id: str | None = None
    metadata: GraphNodeMetadata = Field(default_factory=GraphNodeMetadata)


class GraphEdge(BaseModel):
    id: str
    source: str
    target: str
    relation: EdgeRelation
    similarity: float = Field(ge=0.0, le=1.0)
    is_cycle_edge: bool = False
    is_inferred: bool = False
    basis: str = "Observed citation or structural link"


class SourceStatusItem(BaseModel):
    id: str
    title: str
    url: str | None = None
    domain_type: str
    fetch_status: str
    error_detail: str | None = None


class ProvenanceGraph(BaseModel):
    nodes: list[GraphNode]
    edges: list[GraphEdge]


class GraphMetrics(BaseModel):
    total_sources: int
    independent_primary_count: int
    echo_cluster_count: int
    cycles_detected: int
    avg_echo_similarity: float = Field(ge=0.0, le=1.0)


class SandboxResult(BaseModel):
    claim_id: str
    check_type: str
    command_or_snippet: str
    exit_code: int
    stdout: str
    stderr: str
    verified: bool
    summary: str


class BriefingResult(BaseModel):
    script: str
    audio_base64: str | None = None
    provider: Literal["elevenlabs", "local_fallback"] = "local_fallback"


class AnalyzeResponse(BaseModel):
    analysis_id: str
    generated_at: str
    claims: list[ExtractedClaim]
    overall_independence_score: int = Field(ge=0, le=100)
    echo_risk_level: EchoRiskLevel
    metrics: GraphMetrics
    source_statuses: list[SourceStatusItem] = Field(default_factory=list)
    graph: ProvenanceGraph
    sandbox_results: list[SandboxResult]
    briefing: BriefingResult | None = None
    limitations: list[str] = Field(default_factory=list)
    adaption_fingerprint_provider: Literal["adaption", "local_shingle"] = "local_shingle"


class DemoScenario(BaseModel):
    id: str
    title: str
    subtitle: str
    category: str
    input_type: InputType
    content: str
    sources: list[SourceInput]


class ScenariosResponse(BaseModel):
    scenarios: list[DemoScenario]


class HealthResponse(BaseModel):
    status: Literal["ok"] = "ok"
    service: str = "truthdecay-backend"
    version: str = "0.1.0"
