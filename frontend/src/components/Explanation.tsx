"use client";

import { useState } from "react";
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

  const handleToggle = async () => {
    if (expanded) {
      setExpanded(false);
      return;
    }
    if (data) {
      setExpanded(true);
      return;
    }
    setLoading(true);
    setError("");
    try {
      const result = await explainMatch(jobDescription, resumeId, score);
      setData(result);
      setExpanded(true);
    } catch (e: unknown) {
      setError(e instanceof Error ? e.message : "Failed to load explanation");
    } finally {
      setLoading(false);
    }
  };

  return (
    <div className="mt-2">
      <button
        onClick={handleToggle}
        className="text-sm text-blue-600 hover:text-blue-800 font-medium"
        disabled={loading}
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
