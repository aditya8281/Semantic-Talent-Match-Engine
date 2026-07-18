"use client";

import { useState, useRef } from "react";
import { explainMatch, ExplainResponse } from "@/api/client";

interface ExplanationProps {
  jobDescription: string;
  resumeId: string;
  score: number;
}

export default function Explanation({ jobDescription, resumeId, score }: ExplanationProps) {
  const [data, setData] = useState<ExplainResponse | null>(null);
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState("");
  const [expanded, setExpanded] = useState(false);
  const fetchingRef = useRef(false);
  const abortRef = useRef<AbortController | null>(null);

  const handleToggle = async () => {
    if (loading || fetchingRef.current) return;

    if (expanded) {
      setExpanded(false);
      return;
    }
    if (data) {
      setExpanded(true);
      return;
    }

    fetchingRef.current = true;
    setLoading(true);
    setError("");

    abortRef.current?.abort();
    const controller = new AbortController();
    abortRef.current = controller;

    try {
      const result = await explainMatch(jobDescription, resumeId, score, controller.signal);
      if (controller.signal.aborted) return;
      setData(result);
      setExpanded(true);
    } catch (e: unknown) {
      if (e instanceof DOMException && e.name === "AbortError") return;
      setError(e instanceof Error ? e.message : "Failed to load explanation");
    } finally {
      if (!controller.signal.aborted) {
        fetchingRef.current = false;
        setLoading(false);
      }
    }
  };

  return (
    <div className="mt-3">
      <button
        onClick={handleToggle}
        className="inline-flex items-center gap-1.5 text-sm text-silk-400 hover:text-silk-300 font-medium transition-colors"
        disabled={loading}
        aria-expanded={expanded}
      >
        <svg
          className={`w-3.5 h-3.5 transition-transform ${expanded ? "rotate-90" : ""}`}
          fill="none" stroke="currentColor" viewBox="0 0 24 24" aria-hidden="true"
        >
          <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M9 5l7 7-7 7" />
        </svg>
        {loading ? "Loading explanation…" : expanded ? "Hide explanation" : "Explain match"}
      </button>

      {/* Skeleton loader */}
      {loading && (
        <div className="mt-2 p-4 rounded-lg overflow-hidden">
          <div className="h-3 skeleton-shimmer rounded w-full mb-2" />
          <div className="h-3 skeleton-shimmer rounded w-3/4" />
        </div>
      )}

      {expanded && data && (
        <div className="mt-2 p-4 bg-ink-700 rounded-lg border border-ink-600 text-sm text-ink-200">
          <p className="leading-relaxed">{data.explanation}</p>
          {data.key_strengths.length > 0 && (
            <div className="mt-2 pt-2 border-t border-ink-600">
              <span className="text-xs font-semibold text-emerald-400">Strengths: </span>
              <div className="flex flex-wrap gap-1.5 mt-1">
                {data.key_strengths.map((s) => (
                  <span key={`s-${s}`} className="inline-block px-2 py-0.5 text-xs font-medium bg-emerald-900/30 text-emerald-300 rounded-full">
                    {s}
                  </span>
                ))}
              </div>
            </div>
          )}
          {data.key_gaps.length > 0 && (
            <div className="mt-2">
              <span className="text-xs font-semibold text-red-400">Gaps: </span>
              <div className="flex flex-wrap gap-1.5 mt-1">
                {data.key_gaps.map((g) => (
                  <span key={`g-${g}`} className="inline-block px-2 py-0.5 text-xs font-medium bg-red-900/30 text-red-300 border border-red-700/50 rounded-full">
                    {g}
                  </span>
                ))}
              </div>
            </div>
          )}
        </div>
      )}

      {error && (
        <div className="mt-2 flex items-center gap-2 text-sm text-red-400">
          <span>{error}</span>
          <button
            onClick={() => { setError(""); setData(null); }}
            className="text-xs text-red-400 underline hover:text-red-300"
          >
            Retry
          </button>
        </div>
      )}
    </div>
  );
}
