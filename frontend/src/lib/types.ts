export type InputType = "text" | "markdown" | "url";

export type NodeType =
  | "PRIMARY_ANCHOR"
  | "SECONDARY_DOC"
  | "AI_ECHO_CLUSTER"
  | "UNVERIFIED"
  | "GROUND_TRUTH_EXECUTION";

export type EdgeRelation = "CITES" | "PARAPHRASES" | "CONTRADICTS" | "VERIFIES";

export type EchoRiskLevel = "LOW" | "MODERATE" | "HIGH" | "CRITICAL";

export type ClaimVerdict =
  | "VERIFIED_PRIMARY"
  | "VERIFIED_BY_SANDBOX"
  | "REFUTED_BY_SANDBOX"
  | "CIRCULAR_ECHO"
  | "UNVERIFIED";

export interface SourceInput {
  id?: string;
  url?: string | null;
  title: string;
  excerpt: string;
  domain_type?: "primary_spec" | "official_docs" | "git_commit" | "blog" | "wiki" | "unknown";
  cites?: string[];
}

export interface AnalyzeRequest {
  input_type: InputType;
  content: string;
  urls?: string[];
  sources?: SourceInput[];
  run_sandbox?: boolean;
  include_briefing?: boolean;
}

export interface ExtractedClaim {
  id: string;
  text: string;
  claim_type: "technical_cli" | "python_code" | "rfc_spec" | "general";
  verdict: ClaimVerdict;
  independence_score: number;
  echo_risk_level: EchoRiskLevel;
  target_symbol?: string | null;
}

export interface GraphNodeMetadata {
  url?: string | null;
  excerpt?: string | null;
  domain_type?: string | null;
  stdout?: string | null;
  stderr?: string | null;
  exit_code?: number | null;
  command?: string | null;
  tier: number;
}

export interface GraphNode {
  id: string;
  label: string;
  node_type: NodeType;
  trust_weight: number;
  similarity_fingerprint: string;
  cluster_id?: string | null;
  metadata: GraphNodeMetadata;
}

export interface GraphEdge {
  id: string;
  source: string;
  target: string;
  relation: EdgeRelation;
  similarity: number;
  is_cycle_edge: boolean;
  is_inferred: boolean;
  basis: string;
}

export interface SourceStatusItem {
  id: string;
  title: string;
  url?: string | null;
  domain_type: string;
  fetch_status: string;
  error_detail?: string | null;
}

export interface GraphMetrics {
  total_sources: number;
  independent_primary_count: number;
  echo_cluster_count: number;
  cycles_detected: number;
  avg_echo_similarity: number;
}

export interface SandboxResult {
  claim_id: string;
  check_type: string;
  command_or_snippet: string;
  exit_code: number;
  stdout: string;
  stderr: string;
  verified: boolean;
  summary: string;
}

export interface BriefingResult {
  script: string;
  audio_base64?: string | null;
  provider: "elevenlabs" | "local_fallback";
}

export interface AnalyzeResponse {
  analysis_id: string;
  generated_at: string;
  claims: ExtractedClaim[];
  overall_independence_score: number;
  echo_risk_level: EchoRiskLevel;
  metrics: GraphMetrics;
  source_statuses: SourceStatusItem[];
  graph: {
    nodes: GraphNode[];
    edges: GraphEdge[];
  };
  sandbox_results: SandboxResult[];
  briefing?: BriefingResult | null;
  limitations: string[];
  adaption_fingerprint_provider: "adaption" | "local_shingle";
}

export interface DemoScenario {
  id: string;
  title: string;
  subtitle: string;
  category: string;
  input_type: InputType;
  content: string;
  sources: SourceInput[];
}

export interface HealthResponse {
  status: "ok";
  service: string;
  version: string;
}
