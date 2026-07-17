"use client";

import { useState, useCallback, useRef } from "react";
import SearchBar from "@/components/SearchBar";
import ResultList from "@/components/ResultList";
import ErrorMessage from "@/components/ErrorMessage";
import { searchResumes, rankResumes, type CandidateResult, ApiError } from "@/api/client";

function EmptyState() {
  return (
    <div className="mt-10 text-center py-12 px-4">
      <div className="inline-flex items-center justify-center w-16 h-16 rounded-full bg-blue-50 mb-4">
        <svg className="w-8 h-8 text-blue-400" fill="none" stroke="currentColor" viewBox="0 0 24 24" aria-hidden="true">
          <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={1.5} d="M21 21l-6-6m2-5a7 7 0 11-14 0 7 7 0 0114 0z" />
        </svg>
      </div>
      <h3 className="text-lg font-semibold text-gray-700 mb-2">Find the best talent</h3>
      <p className="text-sm text-gray-500 max-w-md mx-auto">
        Paste a job description above to search through candidates. Results include
        compatibility scores, skill matches, and detailed explanations.
      </p>
      <div className="mt-6 flex items-center justify-center gap-2 text-xs text-gray-400">
        <span className="inline-flex items-center gap-1 px-2 py-0.5 bg-gray-100 rounded">
          Min 10 characters
        </span>
        <span className="inline-flex items-center gap-1 px-2 py-0.5 bg-gray-100 rounded">
          Up to 50 results
        </span>
      </div>
    </div>
  );
}

function LoadingSkeleton() {
  return (
    <div className="mt-8" role="status" aria-live="polite">
      <div className="flex flex-col items-center gap-3 mb-6">
        <div className="w-6 h-6 border-2 border-blue-500 border-t-transparent rounded-full animate-spin" />
        <span className="text-sm text-gray-500">Searching candidates…</span>
      </div>
      <div className="grid grid-cols-1 md:grid-cols-2 gap-4">
        {[1, 2, 3, 4].map((i) => (
          <div key={i} className="p-4 bg-white rounded-lg border border-gray-200 shadow-sm">
            <div className="flex items-center gap-2 mb-3">
              <div className="w-6 h-6 bg-gray-100 rounded-full" />
              <div className="h-4 bg-gray-100 rounded w-24" />
            </div>
            <div className="h-3 bg-gray-100 rounded w-full mb-2" />
            <div className="h-3 bg-gray-100 rounded w-3/4 mb-2" />
            <div className="h-3 bg-gray-100 rounded w-1/2" />
          </div>
        ))}
      </div>
    </div>
  );
}

export default function Home() {
  const [results, setResults] = useState<CandidateResult[]>([]);
  const [allFetched, setAllFetched] = useState<CandidateResult[]>([]);
  const [latencyMs, setLatencyMs] = useState(0);
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState("");
  const [errorType, setErrorType] = useState<string>("");
  const [lastQuery, setLastQuery] = useState("");
  const [visibleCount, setVisibleCount] = useState(10);
  const [hasSearched, setHasSearched] = useState(false);
  const [reRanking, setReRanking] = useState(false);
  const abortRef = useRef<AbortController | null>(null);

  const handleSearch = useCallback(async (query: string) => {
    abortRef.current?.abort();
    const controller = new AbortController();
    abortRef.current = controller;

    setError("");
    setErrorType("");
    setResults([]);
    setAllFetched([]);
    setLastQuery(query);
    setVisibleCount(10);
    setLoading(true);
    setHasSearched(true);

    try {
      const res = await searchResumes(query, 30, controller.signal);
      if (controller.signal.aborted) return;

      setAllFetched(res.results ?? []);
      setResults((res.results ?? []).slice(0, 10));
      setLatencyMs(res.latency_ms);
    } catch (e: unknown) {
      if (e instanceof DOMException && e.name === "AbortError") return;
      const is429 = e instanceof ApiError && e.isRateLimit;
      const isServer = e instanceof ApiError && e.isServerError;
      const isNetwork = e instanceof TypeError && e.message.includes("fetch");
      if (is429) setErrorType("rate-limit");
      else if (isServer) setErrorType("server");
      else if (isNetwork) setErrorType("network");
      else setErrorType("generic");
      setError(e instanceof Error ? e.message : "Search failed");
    } finally {
      setLoading(false);
    }
  }, []);

  const handleShowMore = useCallback(() => {
    const next = visibleCount + 10;
    setResults(allFetched.slice(0, next));
    setVisibleCount(next);
  }, [visibleCount, allFetched]);

  const handleReRank = useCallback(async () => {
    if (allFetched.length === 0) return;
    setReRanking(true);
    try {
      const ids = allFetched.map((r) => r.resume_id);
      const res = await rankResumes(lastQuery, ids, allFetched.length);
      if (!res.results) return;
      setAllFetched(res.results);
      setResults(res.results.slice(0, visibleCount));
    } catch {
      // silently fail — results stay as-is
    } finally {
      setReRanking(false);
    }
  }, [allFetched, lastQuery, visibleCount]);

  const handleRetry = useCallback(() => {
    if (lastQuery) handleSearch(lastQuery);
  }, [lastQuery, handleSearch]);

  const totalAvailable = allFetched.length;
  const hasMore = visibleCount < totalAvailable;

  return (
    <main className="max-w-4xl mx-auto px-4 py-8">
      {/* Header */}
      <header className="mb-8">
        <h1 className="text-2xl font-bold text-gray-900">Semantic Talent Match</h1>
        <p className="text-sm text-gray-500 mt-1">
          AI-powered resume matching &mdash; paste a job description to find the best candidates
        </p>
      </header>

      <SearchBar onSearch={handleSearch} loading={loading} />

      {/* Loading state */}
      {loading && <LoadingSkeleton />}

      {/* Error state */}
      {error && !loading && (
        <div className="mt-6">
          <ErrorMessage message={error} onDismiss={() => { setError(""); setErrorType(""); }} />
          {(errorType === "network" || errorType === "rate-limit" || errorType === "server") && (
            <div className="mt-3 flex justify-center">
              <button
                onClick={handleRetry}
                className="px-5 py-2 text-sm font-medium text-blue-700 bg-blue-50 border border-blue-200 rounded-lg hover:bg-blue-100 transition-colors"
              >
                Try again
              </button>
            </div>
          )}
        </div>
      )}

      {/* Empty results (search executed, nothing found) */}
      {!loading && hasSearched && !error && results.length === 0 && (
        <div className="mt-10 text-center py-12 px-4">
          <div className="inline-flex items-center justify-center w-16 h-16 rounded-full bg-gray-100 mb-4">
            <svg className="w-8 h-8 text-gray-400" fill="none" stroke="currentColor" viewBox="0 0 24 24" aria-hidden="true">
              <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={1.5} d="M21 21l-6-6m2-5a7 7 0 11-14 0 7 7 0 0114 0z" />
            </svg>
          </div>
          <h3 className="text-lg font-semibold text-gray-700 mb-2">No matching candidates found</h3>
          <p className="text-sm text-gray-500 max-w-md mx-auto mb-4">
            The search found no resumes that match your job description. Try broadening your search with more general terms or different keywords.
          </p>
          <button
            onClick={handleRetry}
            className="px-5 py-2 text-sm font-medium text-blue-700 bg-blue-50 border border-blue-200 rounded-lg hover:bg-blue-100 transition-colors"
          >
            Search again
          </button>
        </div>
      )}

      {/* Results */}
      {results.length > 0 && !loading && (
        <div className="mt-6">
          <ResultList results={results} jobDescription={lastQuery} latencyMs={latencyMs} />
          <div className="mt-4 flex items-center justify-center gap-3">
            {hasMore && (
              <button
                onClick={handleShowMore}
                className="px-6 py-2.5 text-sm font-medium text-blue-700 bg-white border border-blue-200 rounded-lg hover:bg-blue-50 transition-colors"
              >
                Show more results ({totalAvailable - visibleCount} remaining)
              </button>
            )}
            <button
              onClick={handleReRank}
              disabled={reRanking}
              className="px-6 py-2.5 text-sm font-medium text-gray-700 bg-white border border-gray-300 rounded-lg hover:bg-gray-50 disabled:text-gray-400 disabled:cursor-not-allowed transition-colors"
            >
              {reRanking ? "Re-ranking…" : "↻ Re-rank with transformer"}
            </button>
          </div>
          <p className="mt-2 text-center text-xs text-gray-400">
            Showing {results.length} of {totalAvailable} candidates
          </p>
        </div>
      )}

      {/* Initial empty state (no search yet) */}
      {!loading && !hasSearched && !error && <EmptyState />}
    </main>
  );
}
