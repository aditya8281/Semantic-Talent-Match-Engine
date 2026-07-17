import type { BatchResultItem } from "@/api/client";
import CompatibilityGauge from "./CompatibilityGauge";
import SkillMatchPanel from "./SkillMatchPanel";
import SuggestionList from "./SuggestionList";
import ArchetypeBadge from "./ArchetypeBadge";

interface BatchResultListProps {
  results: BatchResultItem[];
  errors: { filename: string; error: string }[];
}

function ExperienceBadge({ years, level }: { years: number | null; level: string | null }) {
  if (years == null && level == null) return null;
  const parts: string[] = [];
  if (years != null) parts.push(`${years}y exp`);
  if (level) parts.push(level.charAt(0).toUpperCase() + level.slice(1));
  return (
    <span className="inline-flex items-center gap-1 text-xs text-gray-500 bg-gray-100 rounded-full px-2 py-0.5">
      {parts.join(" · ")}
    </span>
  );
}

function ResultCard({ item }: { item: BatchResultItem }) {
  const judgeLabels: [string, string][] = [
    ["semantic", "Sem"],
    ["skills", "Skil"],
    ["experience", "Exp"],
    ["education", "Edu"],
    ["projects", "Proj"],
  ];

  return (
    <div className="bg-white rounded-lg border border-gray-200 shadow-sm p-6">
      <div className="flex items-start gap-6">
        {/* Compact gauge */}
        <div className="flex-shrink-0 w-24">
          <CompatibilityGauge score={item.score} />
        </div>

        {/* Details */}
        <div className="flex-1 min-w-0 space-y-3">
          <div>
            <div className="flex items-center gap-2 flex-wrap">
              <h3 className="text-sm font-semibold text-gray-800 truncate">
                #{item.rank} &mdash; {item.filename}
              </h3>
              <ExperienceBadge years={item.experience_years} level={item.education_level} />
              {item.meta_judge && (
                <ArchetypeBadge archetype={item.meta_judge.archetype} confidence={item.meta_judge.confidence} />
              )}
            </div>
            <p className="text-xs text-gray-500 mt-0.5">{item.explanation}</p>
          </div>

          {/* Judge scores mini-bars */}
          {item.judge_scores && (
            <div className="flex gap-2.5 flex-wrap">
              {judgeLabels.map(([key, label]) => {
                const v = item.judge_scores![key as keyof typeof item.judge_scores];
                if (v == null) return null;
                return (
                  <div key={key} className="flex items-center gap-1.5">
                    <span className="text-[10px] font-medium text-gray-500 w-6 text-right">{label}</span>
                    <div className="w-12 bg-gray-100 rounded-full h-1.5 overflow-hidden">
                      <div className="h-full rounded-full bg-blue-400 transition-all" style={{ width: `${Math.round(v * 100)}%` }} />
                    </div>
                    <span className="text-[10px] text-gray-600 w-5">{Math.round(v * 100)}</span>
                  </div>
                );
              })}
            </div>
          )}

          <SkillMatchPanel
            matched={item.matched_skills}
            related={item.related_skills}
            gaps={item.gaps}
          />
          <SuggestionList suggestions={item.suggestions} />

          {/* Skill breakdown */}
          {item.skill_breakdown && item.skill_breakdown.length > 0 && (
            <details className="group mt-1">
              <summary className="text-[11px] font-medium text-gray-500 cursor-pointer hover:text-gray-700 select-none">
                Skill Details ({item.skill_breakdown.length})
              </summary>
              <ul className="mt-1.5 space-y-0.5">
                {item.skill_breakdown.map((ev, i) => (
                  <li key={i} className="text-[11px] text-gray-500 leading-relaxed pl-2 border-l-2 border-gray-200">{ev}</li>
                ))}
              </ul>
            </details>
          )}
        </div>
      </div>
    </div>
  );
}

export default function BatchResultList({ results, errors }: BatchResultListProps) {
  if (results.length === 0 && errors.length === 0) return null;

  const top = results[0];
  const topScore = top ? top.score : 0;

  return (
    <div className="mt-8">
      {/* Summary */}
      <div className="flex items-center justify-between mb-4">
        <h2 className="text-lg font-semibold text-gray-800">
          Results ({results.length})
        </h2>
        {top && (
          <div className="text-right">
            <span className="text-sm text-gray-500">Top match: </span>
            <span className="text-sm font-bold text-gray-800">
              {Math.round(topScore * 100)}%
            </span>
            <span className="text-xs text-gray-400 ml-1">
              &middot; {top.filename}
            </span>
          </div>
        )}
      </div>

      {/* Errors */}
      {errors.length > 0 && (
        <div className="mb-4 p-3 bg-red-50 border border-red-200 rounded-lg">
          <p className="text-xs font-semibold text-red-700 mb-1">
            {errors.length} file{errors.length > 1 ? "s" : ""} skipped
          </p>
          <ul className="space-y-0.5">
            {errors.map((e, i) => (
              <li key={i} className="text-xs text-red-600">
                {e.filename}: {e.error}
              </li>
            ))}
          </ul>
        </div>
      )}

      {/* Ranked results */}
      <div className="space-y-3">
        {results.map((item) => (
          <ResultCard key={`${item.filename}-${item.rank}`} item={item} />
        ))}
      </div>
    </div>
  );
}
