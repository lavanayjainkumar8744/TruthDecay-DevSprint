"use client";

import { useEffect, useState } from "react";
import { fetchScenarios, runAnalysis } from "@/lib/api";
import type {
  AnalyzeRequest,
  AnalyzeResponse,
  DemoScenario,
  GraphEdge,
  GraphNode,
} from "@/lib/types";
import { InputStudio } from "@/components/InputStudio";
import { ProvenanceGraph } from "@/components/ProvenanceGraph";
import { NodeInspector } from "@/components/NodeInspector";
import { MetricsHeader } from "@/components/MetricsHeader";
import { AuditExport } from "@/components/AuditExport";

export default function HomePage() {
  const [scenarios, setScenarios] = useState<DemoScenario[]>([]);
  const [result, setResult] = useState<AnalyzeResponse | null>(null);
  const [selectedNode, setSelectedNode] = useState<GraphNode | null>(null);
  const [selectedEdge, setSelectedEdge] = useState<GraphEdge | null>(null);
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState<string | null>(null);

  useEffect(() => {
    fetchScenarios()
      .then(setScenarios)
      .catch(() => {});
  }, []);

  const handleAnalyze = async (payload: AnalyzeRequest) => {
    setLoading(true);
    setError(null);
    try {
      const res = await runAnalysis(payload);
      setResult(res);
      setSelectedNode(res.graph.nodes[0] ?? null);
      setSelectedEdge(null);
    } catch (err) {
      setError(err instanceof Error ? err.message : "Could not complete source check.");
    } finally {
      setLoading(false);
    }
  };

  const resetToStart = () => {
    setResult(null);
    setSelectedNode(null);
    setSelectedEdge(null);
    setError(null);
  };

  return (
    <main className="mx-auto max-w-[1440px] px-4 sm:px-6 py-6 flex flex-col gap-6">
      {/* Top Bar */}
      <header className="flex flex-wrap items-center justify-between gap-4 border-b border-[#D7E1E8] pb-4">
        <div className="flex items-center gap-4">
          <span className="text-lg font-semibold text-[#17324D] tracking-tight">
            TruthDecay
          </span>
          <span className="text-xs text-[#52606D]">Source-dependency &amp; provenance check</span>
        </div>

        {result && (
          <div className="flex flex-wrap items-center gap-2">
            <button
              type="button"
              onClick={resetToStart}
              className="rounded border border-[#D7E1E8] bg-white hover:bg-[#F3F7FA] px-3 py-1.5 text-xs font-medium text-[#236A9B] cursor-pointer"
            >
              New check
            </button>
            <AuditExport result={result} />
          </div>
        )}
      </header>

      {error && (
        <div
          role="alert"
          className="rounded border border-[#A43D3D] bg-white px-4 py-3 text-sm text-[#A43D3D]"
        >
          {error}
        </div>
      )}

      {/* Start screen (hidden once results exist) */}
      {!result ? (
        <div className="py-4">
          <InputStudio scenarios={scenarios} loading={loading} onAnalyze={handleAnalyze} />
        </div>
      ) : (
        /* Results workspace: finding + 3 columns (260px | flexible | 360px) */
        <div className="flex flex-col gap-5">
          <MetricsHeader result={result} />

          <div className="grid grid-cols-1 lg:grid-cols-[260px_minmax(0,1fr)_360px] gap-4 items-start">
            {/* Column 1: Sources list (260px) */}
            <aside className="bg-white border border-[#D7E1E8] rounded-lg p-4 flex flex-col gap-3">
              <h2 className="text-base font-semibold text-[#17324D]">Sources</h2>
              <ul className="divide-y divide-[#D7E1E8]">
                {result.source_statuses.map((src) => {
                  const graphNode = result.graph.nodes.find((n) => n.id === src.id);
                  const isSelected = selectedNode?.id === src.id;
                  return (
                    <li key={src.id} className="py-2 first:pt-0 last:pb-0">
                      <button
                        type="button"
                        onClick={() => {
                          if (graphNode) {
                            setSelectedNode(graphNode);
                            setSelectedEdge(null);
                          }
                        }}
                        className={`w-full text-left rounded p-1.5 transition cursor-pointer ${
                          isSelected ? "bg-[#F3F7FA]" : "hover:bg-[#F3F7FA]"
                        }`}
                      >
                        <p className="text-xs font-medium text-[#17324D] leading-snug">
                          {src.title}
                        </p>
                        <p className="text-[11px] text-[#52606D] mt-0.5">
                          {src.domain_type} · {src.fetch_status}
                        </p>
                      </button>
                    </li>
                  );
                })}
              </ul>
            </aside>

            {/* Column 2: Provenance graph (flexible) */}
            <ProvenanceGraph
              claimText={result.claims[0]?.text ?? ""}
              nodes={result.graph.nodes}
              edges={result.graph.edges}
              selectedNodeId={selectedNode?.id ?? null}
              selectedEdgeId={selectedEdge?.id ?? null}
              onSelectNode={(n) => {
                setSelectedNode(n);
                setSelectedEdge(null);
              }}
              onSelectEdge={(e) => {
                setSelectedEdge(e);
                setSelectedNode(null);
              }}
            />

            {/* Column 3: Evidence detail (360px) */}
            <NodeInspector
              node={selectedNode}
              edge={selectedEdge}
              nodes={result.graph.nodes}
              sourceStatuses={result.source_statuses}
              sandboxResults={result.sandbox_results}
            />
          </div>

          {/* Limitations footer */}
          {result.limitations.length > 0 && (
            <footer className="bg-white border border-[#D7E1E8] rounded-lg px-4 py-3 text-xs text-[#52606D] flex flex-col gap-1">
              <strong className="text-[#17324D]">Limitations</strong>
              {result.limitations.map((lim, i) => (
                <p key={i}>• {lim}</p>
              ))}
            </footer>
          )}
        </div>
      )}
    </main>
  );
}
