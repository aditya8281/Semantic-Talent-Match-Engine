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
    <div className="mt-2">
      <button
        onClick={handleToggle}
        className="text-sm text-blue-600 hover:text-blue-800 font-medium"
        disabled={loading}
        aria-expanded={expanded}
      >
        {loading ? "Loading..." : expanded ? "Hide explanation" : "Explain match"}
      </button>
      {expanded && data && (
        <div className="mt-2 p-3 bg-gray-50 rounded-lg text-sm text-gray-700">
          <p>{data.explanation}</p>
          {data.key_strengths.length > 0 && (
            <div className="mt-2">
              <span className="font-semibold text-green-700">Strengths: </span>
              {data.key_strengths.join(", ")}
            </div>
          )}
          {data.key_gaps.length > 0 && (
            <div className="mt-1">
              <span className="font-semibold text-red-700">Gaps: </span>
              {data.key_gaps.join(", ")}
            </div>
          )}
        </div>
      )}
      {error && <p className="mt-1 text-sm text-red-600">{error}</p>}
    </div>
  );
}
