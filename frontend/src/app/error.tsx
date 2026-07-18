"use client";

export default function Error({
  error,
  reset,
}: {
  error: Error & { digest?: string };
  reset: () => void;
}) {
  return (
    <main className="max-w-4xl mx-auto px-4 py-8">
      <div className="p-6 bg-red-900/30 border border-red-700/50 rounded-xl">
        <h2 className="text-lg font-bold text-red-300 mb-2">Something went wrong</h2>
        <p className="text-sm text-red-200 mb-4">
          {error.message || "An unexpected error occurred"}
        </p>
        <button
          onClick={reset}
          className="px-4 py-2 bg-red-700 text-ink-50 rounded hover:bg-red-600 text-sm font-medium transition-colors"
        >
          Try again
        </button>
      </div>
    </main>
  );
}
