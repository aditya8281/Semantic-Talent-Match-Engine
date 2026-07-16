const API_BASE = process.env.NEXT_PUBLIC_API_URL || "http://localhost:8000";

export interface CandidateResult {
  resume_id: string;
  category: string;
  score: number;
  rank: number;
  skills: string;
  education: string;
  experience: string;
}

export interface SearchResponse {
  query_id: string;
  results: CandidateResult[];
  latency_ms: number;
}

export interface ExplainResponse {
  explanation: string;
  key_strengths: string[];
  key_gaps: string[];
}

export async function searchResumes(jd: string, topK = 10): Promise<SearchResponse> {
  const res = await fetch(`${API_BASE}/search`, {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify({ job_description: jd, top_k: topK }),
  });
  if (!res.ok) {
    const err = await res.json().catch(() => ({ detail: res.statusText }));
    throw new Error(err.detail || "Search failed");
  }
  return res.json();
}

export async function explainMatch(
  jd: string,
  resumeId: string,
  score: number
): Promise<ExplainResponse> {
  const res = await fetch(`${API_BASE}/explain`, {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify({
      job_description: jd,
      resume_id: resumeId,
      score,
    }),
  });
  if (!res.ok) {
    const err = await res.json().catch(() => ({ detail: res.statusText }));
    throw new Error(err.detail || "Explanation failed");
  }
  return res.json();
}
