"use client";

import type { AnalyzeResponse } from "@/lib/types";

interface MetricsHeaderProps {
  result: AnalyzeResponse;
}

export function MetricsHeader({ result }: MetricsHeaderProps) {
  const { metrics, sandbox_results } = result;
  const sb = sandbox_results[0];

  let finding =
    "Supplied sources show mixed provenance; inspect the graph and source excerpts before relying on this claim.";
  if (sb && !sb.verified) {
    finding = `Command check did not find the claimed flag or behaviour, and ${metrics.cycles_detected} citation loop(s) appeared across secondary sources.`;
  } else if (metrics.cycles_detected > 0 && metrics.independent_primary_count === 0) {
    finding = `No independent primary source was found. ${metrics.total_sources} supplied sources form ${metrics.cycles_detected} circular citation loop(s).`;
  } else if (metrics.independent_primary_count > 0 && metrics.cycles_detected === 0) {
    finding = `Claim is linked to ${metrics.independent_primary_count} primary source candidate(s) with no circular citation loops detected.`;
  }

  return (
    <section className="flex flex-col gap-2 border-b border-[#D7E1E8] pb-4">
      <p className="text-lg font-medium text-[#17324D] leading-snug">{finding}</p>

      {/* Single-line counts */}
      <p className="text-sm text-[#52606D]">
        {metrics.total_sources} sources checked · {metrics.independent_primary_count} primary source
        candidates · {metrics.cycles_detected} citation loops · {metrics.echo_cluster_count} similar
        passage clusters
      </p>

      {/* Separate evidence indicators explaining how they were counted */}
      <div className="flex flex-wrap gap-x-6 gap-y-1 text-xs text-[#1F2933] pt-1">
        <span>
          <strong>Primary coverage:</strong> {metrics.independent_primary_count} of{" "}
          {metrics.total_sources} sources match specs or official docs
        </span>
        <span>
          <strong>Passage similarity:</strong>{" "}
          {Math.round(metrics.avg_echo_similarity * 100)}% average token/bigram overlap across
          paired non-primary excerpts
        </span>
        <span>
          <strong>Command check:</strong>{" "}
          {sb ? (sb.verified ? "Confirmed" : "Not found") : "Not applicable"}
        </span>
      </div>
    </section>
  );
}
