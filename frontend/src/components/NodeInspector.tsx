"use client";

import type { GraphEdge, GraphNode, SandboxResult, SourceStatusItem } from "@/lib/types";

interface NodeInspectorProps {
  node: GraphNode | null;
  edge: GraphEdge | null;
  nodes: GraphNode[];
  sourceStatuses: SourceStatusItem[];
  sandboxResults: SandboxResult[];
}

function highlightSharedPhrases(text: string, otherText: string) {
  const otherWords = new Set(
    otherText
      .toLowerCase()
      .split(/\W+/)
      .filter((w) => w.length > 3)
  );
  return text.split(/(\s+)/).map((part, idx) => {
    const clean = part.toLowerCase().replace(/[^a-z0-9_]/g, "");
    if (clean.length > 3 && otherWords.has(clean)) {
      return (
        <mark key={idx} className="bg-[#FEF3C7] text-[#1F2933] px-0.5 rounded-sm">
          {part}
        </mark>
      );
    }
    return <span key={idx}>{part}</span>;
  });
}

export function NodeInspector({
  node,
  edge,
  nodes,
  sourceStatuses,
  sandboxResults,
}: NodeInspectorProps) {
  const statusInfo = node ? sourceStatuses.find((s) => s.id === node.id) : null;

  const sourceNode = edge ? nodes.find((n) => n.id === edge.source) : null;
  const targetNode = edge ? nodes.find((n) => n.id === edge.target) : null;

  return (
    <aside className="bg-white border border-[#D7E1E8] rounded-lg p-4 flex flex-col gap-4">
      <h2 className="text-base font-semibold text-[#17324D]">Evidence detail</h2>

      {edge && sourceNode && targetNode ? (
        <div className="flex flex-col gap-3 text-sm">
          <div className="border-b border-[#D7E1E8] pb-2.5">
            <p className="text-xs text-[#52606D]">Selected relationship</p>
            <p className="font-medium text-[#17324D] mt-0.5">
              {sourceNode.label} → {targetNode.label}
            </p>
            <p className="text-xs text-[#1F2933] mt-1">
              Basis:{" "}
              <span className="font-medium">
                {edge.is_inferred
                  ? "Similar wording; copying not proven"
                  : edge.relation === "CITES"
                  ? "Link found on page"
                  : edge.basis}
              </span>
            </p>
          </div>

          <div className="grid grid-cols-1 gap-3">
            <div className="border border-[#D7E1E8] rounded p-3 bg-[#F3F7FA]">
              <p className="text-xs font-medium text-[#17324D] mb-1">{sourceNode.label}</p>
              <p className="font-source-serif text-xs leading-relaxed text-[#1F2933]">
                {highlightSharedPhrases(
                  sourceNode.metadata.excerpt || "No passage excerpt available.",
                  targetNode.metadata.excerpt || ""
                )}
              </p>
            </div>
            <div className="border border-[#D7E1E8] rounded p-3 bg-[#F3F7FA]">
              <p className="text-xs font-medium text-[#17324D] mb-1">{targetNode.label}</p>
              <p className="font-source-serif text-xs leading-relaxed text-[#1F2933]">
                {highlightSharedPhrases(
                  targetNode.metadata.excerpt || "No passage excerpt available.",
                  sourceNode.metadata.excerpt || ""
                )}
              </p>
            </div>
          </div>
        </div>
      ) : node ? (
        <div className="flex flex-col gap-3 text-sm">
          <div className="border-b border-[#D7E1E8] pb-2.5">
            <h3 className="font-semibold text-[#17324D] leading-snug">{node.label}</h3>
            <dl className="mt-2 grid grid-cols-2 gap-x-3 gap-y-1 text-xs">
              <dt className="text-[#52606D]">Source type</dt>
              <dd className="text-[#1F2933]">{node.metadata.domain_type || node.node_type}</dd>
              <dt className="text-[#52606D]">Fetch status</dt>
              <dd className="text-[#1F2933]">{statusInfo?.fetch_status ?? "inline"}</dd>
              <dt className="text-[#52606D]">Date</dt>
              <dd className="text-[#1F2933]">Not published</dd>
            </dl>
          </div>

          {node.metadata.url && (
            <a
              href={node.metadata.url}
              target="_blank"
              rel="noreferrer"
              className="text-xs font-mono text-[#236A9B] hover:underline break-all"
            >
              {node.metadata.url}
            </a>
          )}

          {node.metadata.excerpt && (
            <div className="border border-[#D7E1E8] rounded p-3 bg-[#F3F7FA]">
              <p className="text-xs text-[#52606D] mb-1">Quoted from source</p>
              <p className="font-source-serif text-sm leading-relaxed text-[#1F2933]">
                {node.metadata.excerpt}
              </p>
            </div>
          )}

          {node.metadata.command && (
            <div className="border border-[#D7E1E8] rounded p-3 bg-[#F3F7FA] flex flex-col gap-1.5">
              <div className="flex items-center justify-between text-xs font-mono text-[#17324D]">
                <span>{node.metadata.command}</span>
                <span>exit {node.metadata.exit_code}</span>
              </div>
              {node.metadata.stdout && (
                <pre className="text-xs font-mono text-[#1F2933] whitespace-pre-wrap max-h-40 overflow-y-auto">
                  {node.metadata.stdout}
                </pre>
              )}
            </div>
          )}
        </div>
      ) : (
        <p className="text-sm text-[#52606D]">
          Select any source or arrow in the graph to inspect its metadata, quoted passage, and basis.
        </p>
      )}

      {sandboxResults.length > 0 && (
        <div className="border-t border-[#D7E1E8] pt-3 flex flex-col gap-2">
          <h3 className="text-xs font-semibold text-[#17324D]">Command check results</h3>
          {sandboxResults.map((sb) => (
            <div
              key={sb.claim_id}
              className={`rounded border p-2.5 text-xs ${
                sb.verified
                  ? "border-[#147D75] bg-white text-[#1F2933]"
                  : "border-[#A43D3D] bg-white text-[#1F2933]"
              }`}
            >
              <p className={`font-semibold ${sb.verified ? "text-[#147D75]" : "text-[#A43D3D]"}`}>
                {sb.verified ? "Confirmed by command check" : "Not found in command output"}
              </p>
              <p className="mt-1">{sb.summary}</p>
            </div>
          ))}
        </div>
      )}
    </aside>
  );
}
