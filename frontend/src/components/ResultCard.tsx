import type { CandidateResult } from "@/api/client";
import MatchScore from "./MatchScore";
import Explanation from "./Explanation";

interface ResultCardProps {
  result: CandidateResult;
  jobDescription: string;
}

export default function ResultCard({ result, jobDescription }: ResultCardProps) {
  return (
    <div className="p-4 bg-white rounded-lg border border-gray-200 shadow-sm hover:shadow-md transition-shadow">
      <div className="flex items-start justify-between mb-2">
        <div>
          <span className="text-xs text-gray-400">#{result.rank}</span>
          <span className="ml-2 inline-block px-2 py-0.5 text-xs font-medium bg-blue-100 text-blue-800 rounded-full">
            {result.category}
          </span>
        </div>
      </div>
      <MatchScore score={result.score} />
      <div className="mt-2 text-xs text-gray-600">
        <p><span className="font-medium">Skills:</span> {(result.skills ?? "").slice(0, 120)}{(result.skills ?? "").length > 120 ? "..." : ""}</p>
        <p className="mt-1"><span className="font-medium">Education:</span> {result.education ?? ""}</p>
        <p className="mt-1">
          <span className="font-medium">Experience:</span>{" "}
          {result.experience_years ? `${result.experience_years}y — ` : ""}
          {(result.experience ?? "").slice(0, 150)}{(result.experience ?? "").length > 150 ? "..." : ""}
        </p>
      </div>
      <Explanation
        jobDescription={jobDescription}
        resumeId={result.resume_id}
        score={result.score}
      />
    </div>
  );
}
