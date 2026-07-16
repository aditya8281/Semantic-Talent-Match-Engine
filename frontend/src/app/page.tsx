"use client";

import { useState, useCallback, useRef } from "react";
import SearchBar from "@/components/SearchBar";
import ResultList from "@/components/ResultList";
import ErrorMessage from "@/components/ErrorMessage";
import { searchResumes, type CandidateResult } from "@/api/client";

export default function Home() {
  const [results, setResults] = useState<CandidateResult[]>([]);
  const [latencyMs, setLatencyMs] = useState(0);
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState("");
  const [lastQuery, setLastQuery] = useState("");
  const abortRef = useRef<AbortController | null>(null);

  const handleSearch = useCallback(async (query: string) => {
    abortRef.current?.abort();
    const controller = new AbortController();
    abortRef.current = controller;

    setLoading(true);
    setError("");
    setResults([]);
    setLastQuery(query);
    try {
      const res = await searchResumes(query, 10, controller.signal);
      if (controller.signal.aborted) return;
      setResults(res.results);
      setLatencyMs(res.latency_ms);
    } catch (e: unknown) {
      if (e instanceof DOMException && e.name === "AbortError") return;
      setError(e instanceof Error ? e.message : "Search failed");
    } finally {
      if (!controller.signal.aborted) {
        setLoading(false);
      }
    }
  }, []);

  return (
    <main className="max-w-4xl mx-auto px-4 py-8">
      <header className="mb-8">
        <h1 className="text-2xl font-bold text-gray-900">Semantic Talent Match</h1>
        <p className="text-sm text-gray-500 mt-1">
          AI-powered resume matching &mdash; paste a job description to find the best candidates
        </p>
      </header>

      <SearchBar onSearch={handleSearch} loading={loading} />

      {loading && (
        <div className="mt-6 flex items-center justify-center py-12" role="status" aria-live="polite">
          <div className="animate-spin h-8 w-8 border-4 border-blue-500 border-t-transparent rounded-full" />
          <span className="ml-3 text-gray-500">Searching...</span>
        </div>
      )}

      {error && <ErrorMessage message={error} onDismiss={() => setError("")} />}

      {results.length > 0 && (
        <ResultList results={results} jobDescription={lastQuery} latencyMs={latencyMs} />
      )}
    </main>
  );
}
