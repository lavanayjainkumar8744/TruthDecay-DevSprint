"use client";

import type { AnalyzeResponse } from "@/lib/types";

interface AuditExportProps {
  result: AnalyzeResponse;
}

function downloadBlob(filename: string, content: string, mime: string) {
  const blob = new Blob([content], { type: mime });
  const url = URL.createObjectURL(blob);
  const a = document.createElement("a");
  a.href = url;
  a.download = filename;
  a.click();
  URL.revokeObjectURL(url);
}

export function AuditExport({ result }: AuditExportProps) {
  const exportJson = () => {
    downloadBlob(
      `truthdecay-brief-${result.analysis_id}.json`,
      JSON.stringify(result, null, 2),
      "application/json"
    );
  };

  const exportMarkdown = () => {
    const { metrics } = result;
    const lines = [
      `# TruthDecay Evidence Brief`,
      ``,
      `- **Date (UTC):** ${result.generated_at}`,
      `- **Reference ID:** ${result.analysis_id}`,
      ``,
      `## 1. Claim`,
      ...result.claims.map((c) => `- ${c.text}`),
      ``,
      `## 2. Finding`,
      `${metrics.total_sources} sources checked; ${metrics.independent_primary_count} primary source candidates; ${metrics.cycles_detected} citation loops; ${metrics.echo_cluster_count} similar passage clusters.`,
      ``,
      `## 3. Sources`,
      `| Title | Type | Fetch status | URL |`,
      `| --- | --- | --- | --- |`,
      ...result.source_statuses.map(
        (s) => `| ${s.title} | ${s.domain_type} | ${s.fetch_status} | ${s.url ?? "—"} |`
      ),
      ``,
      `## 4. Observed Citations`,
      ...result.graph.edges
        .filter((e) => !e.is_inferred)
        .map((e) => `- \`${e.source}\` → \`${e.target}\` (${e.relation}): Link found on page / observed check.`),
      ``,
      `## 5. Similar Passages`,
      ...result.graph.edges
        .filter((e) => e.is_inferred)
        .map(
          (e) =>
            `- \`${e.source}\` ↔ \`${e.target}\` (${Math.round(e.similarity * 100)}%): Similar wording; copying not proven.`
        ),
      ``,
      `## 6. Command Checks`,
      ...(result.sandbox_results.length
        ? result.sandbox_results.map((s) => `- \`${s.command_or_snippet}\`: ${s.summary}`)
        : ["- No command check run."]),
      ``,
      `## 7. Evidence Gaps & Limitations`,
      ...result.limitations.map((l) => `- ${l}`),
    ];

    downloadBlob(`truthdecay-brief-${result.analysis_id}.md`, lines.join("\n"), "text/markdown");
  };

  return (
    <div className="flex items-center gap-2">
      <button
        type="button"
        onClick={exportMarkdown}
        className="rounded border border-[#D7E1E8] bg-white hover:bg-[#F3F7FA] px-3 py-1.5 text-xs font-medium text-[#17324D] cursor-pointer"
      >
        Download brief (.md)
      </button>
      <button
        type="button"
        onClick={exportJson}
        className="rounded border border-[#D7E1E8] bg-white hover:bg-[#F3F7FA] px-3 py-1.5 text-xs font-medium text-[#17324D] cursor-pointer"
      >
        Download data (.json)
      </button>
    </div>
  );
}
