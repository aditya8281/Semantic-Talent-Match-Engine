import type { CandidateResult } from "@/api/client";
import ResultCard from "./ResultCard";

interface ResultListProps {
  results: CandidateResult[];
  jobDescription: string;
  latencyMs: number;
}

export default function ResultList({ results, jobDescription, latencyMs }: ResultListProps) {
  if (results.length === 0) return null;

  return (
    <div className="mt-6">
      <div className="flex items-center justify-between mb-2">
        <h2 className="text-lg font-semibold text-ink-50">
          Results ({results.length})
        </h2>
        <span className="text-xs tabular-nums text-ink-300">{latencyMs.toFixed(0)} ms</span>
      </div>
      <div className="grid grid-cols-1 md:grid-cols-2 gap-6">
        {results.map((r, i) => (
          <ResultCard key={r.resume_id} result={r} jobDescription={jobDescription} index={i} />
        ))}
      </div>
    </div>
  );
}
