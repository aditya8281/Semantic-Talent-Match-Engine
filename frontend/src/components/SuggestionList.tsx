import { ArrowRightIcon } from "./Icons";

interface SuggestionListProps {
  suggestions: string[];
}

export default function SuggestionList({ suggestions }: SuggestionListProps) {
  if (suggestions.length === 0) return null;

  return (
    <div>
      <h4 className="text-sm font-semibold text-ink-100 mb-2">
        Suggestions
      </h4>
      <ul className="space-y-3">
        {suggestions.map((s, i) => (
          <li key={i} className="flex gap-2 text-sm text-ink-200">
            <span className="text-silk-400 mt-0.5 flex-shrink-0"><ArrowRightIcon /></span>
            <span>{s}</span>
          </li>
        ))}
      </ul>
    </div>
  );
}
