interface SkillMatchPanelProps {
  matched: string[];
  gaps: string[];
  related?: string[] | null;
}

export default function SkillMatchPanel({ matched, gaps, related }: SkillMatchPanelProps) {
  const hasAny = matched.length > 0 || (related && related.length > 0) || gaps.length > 0;
  if (!hasAny) return null;

  return (
    <div className="space-y-4">
      {/* Matched */}
      {matched.length > 0 && (
        <div>
          <h4 className="text-xs font-semibold text-emerald-400 mb-1.5">
            Matched Skills ({matched.length})
          </h4>
          <div className="flex flex-wrap gap-1.5">
            {matched.map((skill) => (
              <span
                key={`matched-${skill}`}
                className="inline-block px-2.5 py-1 text-xs font-medium bg-emerald-900/30 text-emerald-300 rounded-full"
              >
                {skill}
              </span>
            ))}
          </div>
        </div>
      )}

      {/* Related / synergistic */}
      {related && related.length > 0 && (
        <div>
          <h4 className="text-xs font-semibold text-teal-400 mb-1.5">
            Related Skills ({related.length})
          </h4>
          <div className="flex flex-wrap gap-1.5">
            {related.map((skill) => (
              <span
                key={`related-${skill}`}
                className="inline-block px-2.5 py-1 text-xs font-medium bg-teal-900/30 text-teal-300 border border-teal-700/40 rounded-full"
              >
                ~ {skill}
              </span>
            ))}
          </div>
        </div>
      )}

      {/* Gaps */}
      {gaps.length > 0 && (
        <div>
          <h4 className="text-xs font-semibold text-red-400 mb-1.5">
            Missing Skills ({gaps.length})
          </h4>
          <div className="flex flex-wrap gap-1.5">
            {gaps.map((skill) => (
              <span
                key={`gap-${skill}`}
                className="inline-block px-2.5 py-1 text-xs font-medium bg-red-900/30 text-red-300 border border-red-700/50 rounded-full"
              >
                {skill}
              </span>
            ))}
          </div>
        </div>
      )}
    </div>
  );
}
