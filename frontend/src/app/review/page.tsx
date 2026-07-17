"use client";

import { useState, useCallback, useRef } from "react";
import ResumeUpload from "@/components/ResumeUpload";
import ReviewResult from "@/components/ReviewResult";
import BatchResultList from "@/components/BatchResultList";
import ErrorMessage from "@/components/ErrorMessage";
import { analyzeBatch, type BatchResponse } from "@/api/client";

export default function ReviewPage() {
  const [files, setFiles] = useState<File[]>([]);
  const [jdText, setJdText] = useState("");
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState("");
  const [result, setResult] = useState<BatchResponse | null>(null);
  const abortRef = useRef<AbortController | null>(null);
  const uploadingRef = useRef(false);

  const handleFiles = useCallback((incoming: File[]) => {
    setFiles((prev) => {
      const existing = new Set(prev.map((f) => f.name));
      const deduped = incoming.filter((f) => !existing.has(f.name));
      return [...prev, ...deduped];
    });
  }, []);

  const handleAnalyze = useCallback(async () => {
    if (files.length === 0 || jdText.trim().length < 10 || loading || uploadingRef.current) return;

    abortRef.current?.abort();
    const controller = new AbortController();
    abortRef.current = controller;
    uploadingRef.current = true;

    setLoading(true);
    setError("");
    setResult(null);

    try {
      const res = await analyzeBatch(files, jdText.trim(), controller.signal);
      if (controller.signal.aborted) return;
      setResult(res);
    } catch (e: unknown) {
      if (e instanceof DOMException && e.name === "AbortError") return;
      setError(e instanceof Error ? e.message : "Analysis failed");
    } finally {
      if (!controller.signal.aborted) {
        setLoading(false);
        uploadingRef.current = false;
      }
    }
  }, [files, jdText, loading]);

  const canAnalyze = files.length > 0 && jdText.trim().length >= 10;

  return (
    <main className="max-w-4xl mx-auto px-4 py-8">
      <header className="mb-8">
        <h1 className="text-2xl font-bold text-gray-900">Resume Review</h1>
        <p className="text-sm text-gray-500 mt-1">
          Upload resumes (PDF) and a job description. Get ranked compatibility scores,
          skill gap analysis, and improvement suggestions &mdash; all at once.
        </p>
      </header>

      {/* Input grid */}
      <div className="grid grid-cols-1 md:grid-cols-2 gap-6">
        <ResumeUpload
          files={files}
          onFiles={handleFiles}
          disabled={loading}
        />

        <div>
          <label htmlFor="review-jd" className="block text-sm font-medium text-gray-700 mb-1">
            Job Description
          </label>
          <textarea
            id="review-jd"
            value={jdText}
            onChange={(e) => setJdText(e.target.value)}
            placeholder="Paste the job description here..."
            className="w-full h-32 p-3 border border-gray-300 rounded-lg resize-y focus:outline-none focus:ring-2 focus:ring-blue-500 focus:border-transparent text-sm"
            disabled={loading}
          />
          <div className="flex items-center justify-between mt-2">
            <span className="text-xs text-gray-400">
              {jdText.length < 10 ? "Min 10 characters" : `${jdText.length} chars`}
            </span>
          </div>
        </div>
      </div>

      {/* Analyze button */}
      <div className="mt-6 flex justify-center">
        <button
          onClick={handleAnalyze}
          disabled={!canAnalyze || loading}
          className="px-8 py-2.5 bg-blue-600 text-white rounded-lg font-medium text-sm disabled:bg-gray-300 disabled:cursor-not-allowed hover:bg-blue-700 transition-colors"
        >
          {loading
            ? `Analyzing ${files.length} file${files.length > 1 ? "s" : ""}...`
            : `Analyze ${files.length} file${files.length > 1 ? "s" : ""}`}
        </button>
      </div>

      {/* Loading */}
      {loading && (
        <div className="mt-8 flex items-center justify-center py-12" role="status" aria-live="polite">
          <div className="animate-spin h-8 w-8 border-4 border-blue-500 border-t-transparent rounded-full" />
          <span className="ml-3 text-gray-500">
            Processing {files.length} resume{files.length > 1 ? "s" : ""}&hellip;
          </span>
        </div>
      )}

      {error && <ErrorMessage message={error} onDismiss={() => setError("")} />}

      {/* Results: single = detailed, multiple = ranked list */}
      {result && result.total === 1 && (
        <ReviewResult
          score={result.results[0].score}
          matchedSkills={result.results[0].matched_skills}
          relatedSkills={result.results[0].related_skills ?? null}
          gaps={result.results[0].gaps}
          suggestions={result.results[0].suggestions}
          explanation={result.results[0].explanation}
          experienceYears={result.results[0].experience_years ?? null}
          educationLevel={result.results[0].education_level ?? null}
          hasDegree={result.results[0].has_degree ?? null}
        />
      )}

      {result && result.total > 1 && (
        <BatchResultList results={result.results} errors={result.errors} />
      )}

      {result && result.total === 0 && result.failed > 0 && (
        <div className="mt-8 p-4 bg-red-50 border border-red-200 rounded-lg">
          <p className="text-sm font-semibold text-red-700">
            All {result.failed} file{result.failed > 1 ? "s" : ""} failed
          </p>
          <ul className="mt-1 space-y-0.5">
            {result.errors.map((e, i) => (
              <li key={i} className="text-xs text-red-600">{e.filename}: {e.error}</li>
            ))}
          </ul>
        </div>
      )}
    </main>
  );
}
