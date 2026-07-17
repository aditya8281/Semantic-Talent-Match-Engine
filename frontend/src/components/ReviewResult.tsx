import CompatibilityGauge from "./CompatibilityGauge";
import SkillMatchPanel from "./SkillMatchPanel";
import SuggestionList from "./SuggestionList";

interface ReviewResultProps {
  score: number;
  matchedSkills: string[];
  relatedSkills: string[] | null;
  gaps: string[];
  suggestions: string[];
  explanation: string;
  experienceYears: number | null;
  educationLevel: string | null;
  hasDegree: boolean | null;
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
  hasDegree,
}: ReviewResultProps) {
  return (
    <div className="mt-8">
      <h2 className="text-lg font-semibold text-gray-800 mb-4">
        Review Results
      </h2>

      <div className="grid grid-cols-1 md:grid-cols-3 gap-6">
        {/* Score gauge column */}
        <div className="bg-white rounded-lg border border-gray-200 shadow-sm p-6 flex items-center justify-center">
          <CompatibilityGauge score={score} />
        </div>

        {/* Explanation + skills column */}
        <div className="md:col-span-2 bg-white rounded-lg border border-gray-200 shadow-sm p-5 space-y-4">
          <p className="text-sm text-gray-700 leading-relaxed">{explanation}</p>

          {/* Metadata chips */}
          {(experienceYears || educationLevel) && (
            <div className="flex flex-wrap gap-2">
              {experienceYears && (
                <span className="inline-flex items-center gap-1 text-xs font-medium text-gray-600 bg-gray-100 rounded-full px-3 py-1">
                  <svg className="w-3.5 h-3.5 text-gray-400" fill="none" stroke="currentColor" viewBox="0 0 24 24" aria-hidden="true">
                    <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M12 8v4l3 3m6-3a9 9 0 11-18 0 9 9 0 0118 0z" />
                  </svg>
                  {experienceYears} years experience
                </span>
              )}
              {educationLevel && (
                <span className="inline-flex items-center gap-1 text-xs font-medium text-gray-600 bg-gray-100 rounded-full px-3 py-1">
                  <svg className="w-3.5 h-3.5 text-gray-400" fill="none" stroke="currentColor" viewBox="0 0 24 24" aria-hidden="true">
                    <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M12 14l9-5-9-5-9 5 9 5z" />
                    <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M12 14l6.16-3.422a12.083 12.083 0 01.665 6.479A11.952 11.952 0 0012 20.055a11.952 11.952 0 00-6.824-2.998 12.078 12.078 0 01.665-6.479L12 14z" />
                  </svg>
                  {educationLevel.charAt(0).toUpperCase() + educationLevel.slice(1)}
                </span>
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
        <div className="mt-4 bg-white rounded-lg border border-gray-200 shadow-sm p-5">
          <SuggestionList suggestions={suggestions} />
        </div>
      )}
    </div>
  );
}
