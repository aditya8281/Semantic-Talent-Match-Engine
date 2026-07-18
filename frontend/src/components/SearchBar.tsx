"use client";

import { useState, FormEvent } from "react";

interface SearchBarProps {
  onSearch: (query: string) => void;
  loading: boolean;
}

export default function SearchBar({ onSearch, loading }: SearchBarProps) {
  const [text, setText] = useState("");

  const handleSubmit = (e: FormEvent) => {
    e.preventDefault();
    if (text.trim().length >= 10) {
      onSearch(text.trim());
    }
  };

  return (
    <form onSubmit={handleSubmit} className="w-full">
      <label htmlFor="jd-input" className="block text-sm font-medium text-ink-200 mb-1">
        Job Description
      </label>
      <textarea
        id="jd-input"
        value={text}
        onChange={(e) => setText(e.target.value)}
        placeholder="Paste a job description here to find matching candidates..."
        className="w-full h-32 p-3 bg-ink-900 border border-ink-600 rounded-xl resize-y focus:outline-none focus:ring-2 focus:ring-silk-500 focus:border-transparent text-sm text-ink-50 placeholder-ink-400 transition-shadow hover:shadow-sm"
        disabled={loading}
        maxLength={5000}
      />
      <div className="flex items-center justify-between mt-2">
        <span className="text-xs text-ink-400">
          {text.length < 10
            ? "Min 10 characters"
            : `${text.length} / 5000`}
        </span>
        <button
          type="submit"
          disabled={text.trim().length < 10 || loading}
          className="px-6 py-2 bg-silk-600 text-ink-50 rounded-lg font-medium text-sm disabled:bg-ink-600 disabled:text-ink-400 disabled:cursor-not-allowed hover:bg-silk-500 transition-colors"
        >
          {loading ? "Searching…" : "Search"}
        </button>
      </div>
    </form>
  );
}
