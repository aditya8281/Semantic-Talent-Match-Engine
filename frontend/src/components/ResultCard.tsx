import type { CandidateResult } from "@/api/client";
import MatchScore from "./MatchScore";
import Explanation from "./Explanation";

interface ResultCardProps {
  result: CandidateResult;
  jobDescription: string;
}

export default function ResultCard({ result, jobDescription }: ResultCardProps) {
  const skills = result.skills ?? "";
  const experience = result.experience ?? "";
  const education = result.education ?? "";

  return (
    <div className="p-4 bg-white rounded-lg border border-gray-200 shadow-sm hover:shadow-md transition-all duration-200">
      <div className="flex items-start justify-between mb-3">
        <div className="flex items-center gap-2">
          <span className="inline-flex items-center justify-center w-6 h-6 rounded-full bg-blue-100 text-blue-700 text-xs font-bold">
            {result.rank}
          </span>
          <span className="inline-block px-2 py-0.5 text-xs font-medium bg-blue-100 text-blue-800 rounded-full">
            {result.category}
          </span>
        </div>
        {result.experience_years && (
          <span className="text-xs text-gray-400 whitespace-nowrap">
            {result.experience_years}y exp
          </span>
        )}
      </div>

      <MatchScore score={result.score} />

      <div className="mt-3 space-y-1.5 text-xs text-gray-600">
        {skills && (
          <p>
            <span className="font-medium text-gray-700">Skills:</span>{" "}
            {skills.slice(0, 120)}{skills.length > 120 ? "…" : ""}
          </p>
        )}
        {education && (
          <p>
            <span className="font-medium text-gray-700">Education:</span>{" "}
            {education.slice(0, 100)}{education.length > 100 ? "…" : ""}
          </p>
        )}
        {experience && (
          <p>
            <span className="font-medium text-gray-700">Experience:</span>{" "}
            {experience.slice(0, 150)}{experience.length > 150 ? "…" : ""}
          </p>
        )}
      </div>

      <Explanation
        jobDescription={jobDescription}
        resumeId={result.resume_id}
        score={result.score}
      />
    </div>
  );
}
