import { ArrowRightIcon } from "./Icons";

interface SuggestionListProps {
  suggestions: string[];
}

export default function SuggestionList({ suggestions }: SuggestionListProps) {
  if (suggestions.length === 0) return null;

  return (
    <div>
      <h4 className="text-sm font-semibold text-gray-700 mb-2">
        Suggestions
      </h4>
      <ul className="space-y-2">
        {suggestions.map((s, i) => (
          <li key={i} className="flex gap-2 text-sm text-gray-700">
            <span className="text-blue-500 mt-0.5 flex-shrink-0"><ArrowRightIcon /></span>
            <span>{s}</span>
          </li>
        ))}
      </ul>
    </div>
  );
}
