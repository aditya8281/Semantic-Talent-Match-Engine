import CompatibilityGauge from "./CompatibilityGauge";
import SkillMatchPanel from "./SkillMatchPanel";
import SuggestionList from "./SuggestionList";
import { ClockIcon, GraduationIcon } from "./Icons";
import type { ReactNode } from "react";

interface ReviewResultProps {
  score: number;
  matchedSkills: string[];
  relatedSkills: string[] | null;
  gaps: string[];
  suggestions: string[];
  explanation: string;
  experienceYears: number | null;
  educationLevel: string | null;
}

function InfoChip({ icon, label }: { icon: ReactNode; label: string }) {
  return (
    <span className="inline-flex items-center gap-1.5 text-xs font-medium text-gray-600 bg-gray-100 rounded-full px-3 py-1">
      <span className="text-gray-400" aria-hidden="true">{icon}</span>
      {label}
    </span>
  );
}

export default function ReviewResult({
  score,
  matchedSkills,
  relatedSkills,
  gaps,
  suggestions,
  explanation,
  experienceYears,
  educationLevel,
}: ReviewResultProps) {
  return (
    <div className="mt-8 animate-fadeIn">
      <h2 className="text-lg font-semibold text-gray-800 mb-4">
        Analysis Results
      </h2>

      <div className="grid grid-cols-1 md:grid-cols-3 gap-6">
        {/* Score gauge */}
        <div className="bg-white rounded-xl border border-gray-200 shadow-sm p-6 flex items-center justify-center">
          <CompatibilityGauge score={score} />
        </div>

        {/* Explanation + metadata */}
        <div className="md:col-span-2 bg-white rounded-xl border border-gray-200 shadow-sm p-5 space-y-4">
          <p className="text-sm text-gray-700 leading-relaxed">{explanation}</p>

          {/* Metadata chips */}
          {(experienceYears !== null || educationLevel) && (
            <div className="flex flex-wrap gap-2">
              {experienceYears !== null && (
                <InfoChip icon={<ClockIcon className="w-3.5 h-3.5" />} label={`${experienceYears} years experience`} />
              )}
              {educationLevel && (
                <InfoChip icon={<GraduationIcon className="w-3.5 h-3.5" />} label={educationLevel.charAt(0).toUpperCase() + educationLevel.slice(1)} />
              )}
            </div>
          )}

          <SkillMatchPanel
            matched={matchedSkills}
            related={relatedSkills}
            gaps={gaps}
          />
        </div>
      </div>

      {/* Suggestions */}
      {suggestions.length > 0 && (
        <div className="mt-4 bg-white rounded-xl border border-gray-200 shadow-sm p-5">
          <h3 className="text-sm font-semibold text-gray-800 mb-3">Improvement Suggestions</h3>
          <SuggestionList suggestions={suggestions} />
        </div>
      )}
    </div>
  );
}
