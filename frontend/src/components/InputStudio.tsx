"use client";

import { useState } from "react";
import type { DemoScenario, InputType } from "@/lib/types";

interface InputStudioProps {
  scenarios: DemoScenario[];
  loading: boolean;
  onAnalyze: (payload: {
    input_type: InputType;
    content: string;
    urls?: string[];
    sources?: DemoScenario["sources"];
    run_sandbox: boolean;
    include_briefing: boolean;
  }) => void;
}

export function InputStudio({ scenarios, loading, onAnalyze }: InputStudioProps) {
  const [sourceTab, setSourceTab] = useState<"text" | "urls">("text");
  const [content, setContent] = useState("");
  const [urlsText, setUrlsText] = useState("");
  const [runSandbox, setRunSandbox] = useState(true);

  const handleSubmit = (e: React.FormEvent) => {
    e.preventDefault();
    if (!content.trim() || loading) return;

    const parsedUrls =
      sourceTab === "urls"
        ? urlsText
            .split(/\r?\n/)
            .map((u) => u.trim())
            .filter(Boolean)
            .slice(0, 10)
        : undefined;

    onAnalyze({
      input_type: "text",
      content: content.trim(),
      urls: parsedUrls && parsedUrls.length > 0 ? parsedUrls : undefined,
      run_sandbox: runSandbox,
      include_briefing: false,
    });
  };

  const triggerScenario = (sc: DemoScenario) => {
    setContent(sc.content);
    setSourceTab("text");
    onAnalyze({
      input_type: sc.input_type,
      content: sc.content,
      sources: sc.sources,
      run_sandbox: true,
      include_briefing: false,
    });
  };

  return (
    <section className="mx-auto w-full max-w-[720px] bg-white border border-[#D7E1E8] rounded-lg p-6 sm:p-8 flex flex-col gap-6">
      <div>
        <h1 className="text-2xl font-semibold text-[#17324D] tracking-tight">
          Check where a claim comes from
        </h1>
        <p className="text-sm text-[#1F2933] mt-1.5">
          Compare sources, separate observed citations from similar wording, and inspect primary evidence.
        </p>
      </div>

      <form onSubmit={handleSubmit} className="flex flex-col gap-4">
        <div className="flex flex-col gap-1.5">
          <label htmlFor="claim-input" className="text-sm font-medium text-[#17324D]">
            Your claim
          </label>
          <textarea
            id="claim-input"
            value={content}
            onChange={(e) => setContent(e.target.value)}
            rows={3}
            placeholder="Enter a claim or paste a short passage to check..."
            className="w-full rounded border border-[#D7E1E8] bg-white px-3.5 py-2.5 text-sm text-[#1F2933] placeholder:text-[#6B7280] focus:border-[#236A9B] focus:outline-none"
          />
        </div>

        {/* Source tabs */}
        <div className="flex flex-col gap-2">
          <div className="flex items-center gap-1 border-b border-[#D7E1E8]">
            <button
              type="button"
              onClick={() => setSourceTab("text")}
              className={`px-3 py-2 text-sm font-medium border-b-2 -mb-px transition ${
                sourceTab === "text"
                  ? "border-[#236A9B] text-[#17324D]"
                  : "border-transparent text-[#52606D] hover:text-[#17324D]"
              }`}
            >
              Paste text
            </button>
            <button
              type="button"
              onClick={() => setSourceTab("urls")}
              className={`px-3 py-2 text-sm font-medium border-b-2 -mb-px transition ${
                sourceTab === "urls"
                  ? "border-[#236A9B] text-[#17324D]"
                  : "border-transparent text-[#52606D] hover:text-[#17324D]"
              }`}
            >
              Add URLs
            </button>
          </div>

          {sourceTab === "urls" ? (
            <div className="flex flex-col gap-1">
              <textarea
                value={urlsText}
                onChange={(e) => setUrlsText(e.target.value)}
                rows={4}
                placeholder="Paste 2 to 10 public URLs, one per line"
                className="w-full rounded border border-[#D7E1E8] bg-white px-3.5 py-2.5 text-xs font-mono text-[#1F2933] placeholder:text-[#6B7280] focus:border-[#236A9B] focus:outline-none"
              />
              <p className="text-xs text-[#52606D]">
                Only public HTTP/HTTPS pages are fetched. Private network addresses are blocked.
              </p>
            </div>
          ) : (
            <p className="text-xs text-[#52606D]">
              Include links in your claim text above, or switch to Add URLs to check specific pages.
            </p>
          )}
        </div>

        <div className="flex flex-wrap items-center justify-between gap-3 pt-1">
          <label className="flex items-center gap-2 text-sm text-[#1F2933] cursor-pointer">
            <input
              type="checkbox"
              checked={runSandbox}
              onChange={(e) => setRunSandbox(e.target.checked)}
              className="accent-[#236A9B] rounded"
            />
            <span>Test command claims</span>
          </label>

          <button
            type="submit"
            disabled={loading || !content.trim()}
            className="rounded bg-[#236A9B] hover:bg-[#1C557D] text-white font-medium text-sm px-4 py-2 transition disabled:opacity-50 cursor-pointer"
          >
            {loading ? "Checking sources..." : "Check sources"}
          </button>
        </div>
      </form>

      {/* Demo cases as simple rows with full titles */}
      {scenarios.length > 0 && (
        <div className="border-t border-[#D7E1E8] pt-5 flex flex-col gap-2">
          <h2 className="text-sm font-medium text-[#17324D]">Example cases</h2>
          <div className="divide-y divide-[#D7E1E8] border border-[#D7E1E8] rounded">
            {scenarios.map((sc) => (
              <button
                key={sc.id}
                type="button"
                disabled={loading}
                onClick={() => triggerScenario(sc)}
                className="w-full text-left px-3.5 py-2.5 bg-white hover:bg-[#F3F7FA] transition flex flex-col gap-0.5 disabled:opacity-50 cursor-pointer"
              >
                <span className="text-sm font-medium text-[#236A9B]">{sc.title}</span>
                <span className="text-xs text-[#52606D]">{sc.subtitle}</span>
              </button>
            ))}
          </div>
        </div>
      )}
    </section>
  );
}
