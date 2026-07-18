import type { CandidateResult } from "@/api/client";
import MatchScore from "./MatchScore";
import Explanation from "./Explanation";

interface ResultCardProps {
  result: CandidateResult;
  jobDescription: string;
  index?: number;
}

function SkillBadge({ name }: { name: string }) {
  return (
    <span className="inline-block px-2 py-0.5 text-xs font-medium bg-silk-500/15 text-silk-300 rounded-full max-w-[180px] truncate" title={name}>
      {name}
    </span>
  );
}

export default function ResultCard({ result, jobDescription, index = 0 }: ResultCardProps) {
  const skills = result.skills ?? "";
  const experience = result.experience ?? "";
  const education = result.education ?? "";

  const skillList = skills
    .split(",")
    .map((s) => s.trim())
    .filter(Boolean)
    .slice(0, 8);
  const hasMoreSkills = skills.split(",").filter((s) => s.trim()).length > 8;

  return (
    <div className="p-6 bg-ink-800 rounded-xl border border-ink-600 hover:border-ink-400 transition-all duration-200 animate-fadeIn" style={{ animationDelay: `${index * 60}ms` }}>
      <div className="flex items-start justify-between mb-4">
        <div className="flex items-center gap-2">
          <span className="inline-flex items-center justify-center w-7 h-7 rounded-full bg-silk-500/20 text-silk-300 text-xs font-bold tabular-nums">
            {result.rank}
          </span>
          <span className="inline-block px-2 py-0.5 text-xs font-medium bg-silk-500/20 text-silk-300 rounded-full">
            {result.category}
          </span>
        </div>
        {result.experience_years != null && (
          <span className="text-xs tabular-nums text-ink-300 whitespace-nowrap">
            {result.experience_years}y exp
          </span>
        )}
      </div>

      <MatchScore score={result.score} />

      {/* Skills as badges */}
      {skillList.length > 0 && (
        <div className="mt-4 flex flex-wrap gap-1.5">
          {skillList.map((skill) => (
            <SkillBadge key={skill} name={skill} />
          ))}
          {hasMoreSkills && (
            <span className="text-xs text-ink-300 self-center ml-1">
              + more
            </span>
          )}
        </div>
      )}

      {/* Education & experience */}
      <div className="mt-3 space-y-1 text-xs text-ink-300">
        {education && (
          <p className="truncate">
            <span className="font-medium text-ink-100">Edu:</span> {education}
          </p>
        )}
        {experience && (
          <p className="line-clamp-2">
            <span className="font-medium text-ink-100">Exp:</span> {experience}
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
