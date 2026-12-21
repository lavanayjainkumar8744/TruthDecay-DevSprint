import type { AnalyzeRequest, AnalyzeResponse, DemoScenario, HealthResponse } from "./types";

const API_BASE =
  process.env.NEXT_PUBLIC_API_URL?.replace(/\/+$/, "") || "http://localhost:8000";

export async function fetchHealth(): Promise<HealthResponse> {
  const res = await fetch(`${API_BASE}/api/health`, { cache: "no-store" });
  if (!res.ok) throw new Error(`Health check failed (${res.status})`);
  return res.json();
}

export async function fetchScenarios(): Promise<DemoScenario[]> {
  const res = await fetch(`${API_BASE}/api/scenarios`, { cache: "no-store" });
  if (!res.ok) throw new Error(`Failed to fetch scenarios (${res.status})`);
  const data = await res.json();
  return data.scenarios ?? [];
}

export async function runAnalysis(payload: AnalyzeRequest): Promise<AnalyzeResponse> {
  const res = await fetch(`${API_BASE}/api/analyze`, {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify(payload),
  });
  if (!res.ok) {
    const err = await res.json().catch(() => ({ detail: res.statusText }));
    throw new Error(err.detail || `Analysis failed (${res.status})`);
  }
  return res.json();
}
