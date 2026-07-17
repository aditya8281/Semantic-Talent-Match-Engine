"""
Benchmark Against GPT — evaluates system accuracy vs GPT on resume-JD pairs.

Takes a set of test cases (resume + JD), runs the full analysis pipeline,
and compares the output against a GPT evaluation. Produces structured
comparison metrics.

Usage:
    evaluator = GPTBenchmark(llm_client)
    results = evaluator.benchmark(test_cases)
    results["accuracy"], results["comparisons"]
"""

from __future__ import annotations

import json
import logging
import time
from typing import Any

logger = logging.getLogger(__name__)

# ── Default test cases ─────────────────────────────────────────────────
# Simple resume-JD pairs for quick validation

DEFAULT_TEST_CASES: list[dict[str, str]] = [
    {
        "id": "ds_001",
        "resume": (
            "Senior Data Scientist with 5 years experience in Python, TensorFlow, "
            "and SQL. Built ML models for fraud detection serving 10M users. "
            "MS in Computer Science from Stanford. Published 3 papers at NeurIPS."
        ),
        "jd": (
            "We are looking for a Senior Data Scientist with strong Python and ML skills. "
            "Experience with large-scale data processing and model deployment preferred. "
            "PhD or MS in a quantitative field required."
        ),
    },
    {
        "id": "swe_001",
        "resume": (
            "Full-stack engineer with 3 years experience in React, TypeScript, Node.js. "
            "Built and deployed 3 production web applications. BS in CS."
        ),
        "jd": (
            "Backend Software Engineer needed for our platform team. "
            "Must have strong experience in Python, Go, or Java. "
            "Experience with distributed systems and microservices required."
        ),
    },
    {
        "id": "mle_001",
        "resume": (
            "ML Engineer proficient in PyTorch, Docker, Kubernetes, and MLOps. "
            "Deployed 5 production models. Experience with NLP and computer vision. "
            "MS in AI."
        ),
        "jd": (
            "Machine Learning Engineer needed. Must have experience with PyTorch, "
            "model deployment, and MLOps pipelines. Container experience (Docker/K8s) required."
        ),
    },
    {
        "id": "no_match_001",
        "resume": (
            "Graphic designer with 8 years experience in Adobe Creative Suite, "
            "UI/UX design, and brand identity. BA in Fine Arts."
        ),
        "jd": (
            "Senior Backend Engineer with 5+ years in distributed systems and cloud infrastructure."
        ),
    },
    {
        "id": "partial_001",
        "resume": (
            "Data analyst with Python, SQL, and Tableau skills. "
            "Created dashboards and ran A/B tests. BS in Economics."
        ),
        "jd": (
            "Data Scientist with ML expertise. Must know TensorFlow, PyTorch, "
            "and have experience deploying models. PhD preferred."
        ),
    },
]


class BenchmarkResult:
    """Holds comparison between system analysis and GPT evaluation."""

    __slots__ = (
        "test_id", "system_score", "gpt_score", "score_delta",
        "system_skills", "gpt_skills", "skill_overlap",
        "system_gaps", "gpt_gaps", "gap_overlap",
        "error",
    )

    def __init__(
        self,
        test_id: str,
        system_score: float | None = None,
        gpt_score: float | None = None,
        system_skills: list[str] | None = None,
        gpt_skills: list[str] | None = None,
        system_gaps: list[str] | None = None,
        gpt_gaps: list[str] | None = None,
        error: str | None = None,
    ):
        self.test_id = test_id
        self.system_score = system_score
        self.gpt_score = gpt_score
        self.system_skills = system_skills or []
        self.gpt_skills = gpt_skills or []
        self.system_gaps = system_gaps or []
        self.gpt_gaps = gpt_gaps or []

        self.score_delta = abs((system_score or 0) - (gpt_score or 0))
        skill_set = set(s.lower() for s in self.system_skills)
        gpt_set = set(s.lower() for s in self.gpt_skills)
        self.skill_overlap = len(skill_set & gpt_set)
        self.gap_overlap = len(set(s.lower() for s in self.system_gaps) & set(s.lower() for s in self.gpt_gaps))
        self.error = error

    def to_dict(self) -> dict:
        return {
            "test_id": self.test_id,
            "system_score": round(self.system_score, 3) if self.system_score is not None else None,
            "gpt_score": round(self.gpt_score, 3) if self.gpt_score is not None else None,
            "score_delta": round(self.score_delta, 3),
            "system_skills": self.system_skills,
            "gpt_skills": self.gpt_skills,
            "skill_overlap": self.skill_overlap,
            "score_aligned": self.score_delta < 0.15,
            "error": self.error,
        }


class GPTBenchmark:
    """Benchmark system analysis against GPT evaluations."""

    def __init__(self, llm_client: Any | None = None):
        self.llm_client = llm_client
        self._prompt_template = """You are evaluating resume-JD match quality. Analyze this pair:

Resume: {resume}

Job Description: {jd}

Return a JSON object with:
- "score": float between 0.0 and 1.0
- "matched_skills": list of skills the resume has that the JD asks for
- "missing_skills": list of skills the JD requires but the resume lacks
- "reasoning": brief explanation of the score

Only return valid JSON, no other text.
"""

    def benchmark(
        self,
        test_cases: list[dict[str, str]] | None = None,
        analyze_fn: Any | None = None,
    ) -> dict[str, Any]:
        """Run benchmark on test cases, comparing system vs GPT.

        Args:
            test_cases: list of {"id", "resume", "jd"} dicts
            analyze_fn: callable(resume_text, jd_text) -> dict with score, matched_skills, gaps

        Returns:
            {"accuracy": float, "avg_score_delta": float, "skill_agreement": float,
             "comparisons": [dict], "total": int}
        """
        cases = test_cases or DEFAULT_TEST_CASES
        results: list[BenchmarkResult] = []

        for case in cases:
            test_id = case["id"]
            resume = case["resume"]
            jd = case["jd"]

            # System analysis
            system_result = None
            if analyze_fn:
                try:
                    system_result = analyze_fn(resume, jd)
                except Exception as e:
                    logger.warning("System analysis failed for %s: %s", test_id, e)

            system_score = system_result.get("score") if system_result else None
            system_skills = system_result.get("matched_skills", []) if system_result else []
            system_gaps = system_result.get("gaps", []) if system_result else []

            # GPT evaluation
            gpt_result = None
            if self.llm_client:
                try:
                    gpt_result = self._query_gpt(resume, jd)
                except Exception as e:
                    logger.warning("GPT query failed for %s: %s", test_id, e)

            gpt_score = gpt_result.get("score") if gpt_result else None
            gpt_skills = gpt_result.get("matched_skills", []) if gpt_result else []
            gpt_gaps = gpt_result.get("missing_skills", []) if gpt_result else []

            results.append(BenchmarkResult(
                test_id=test_id,
                system_score=system_score,
                gpt_score=gpt_score,
                system_skills=system_skills,
                gpt_skills=gpt_skills,
                system_gaps=system_gaps,
                gpt_gaps=gpt_gaps,
            ))

        # Aggregate metrics
        scored = [r for r in results if r.system_score is not None and r.gpt_score is not None]
        avg_delta = sum(r.score_delta for r in scored) / len(scored) if scored else 0
        aligned = sum(1 for r in scored if r.score_delta < 0.15)
        accuracy = aligned / len(scored) if scored else 0

        skill_sets = [r for r in results if r.system_skills or r.gpt_skills]
        skill_agreement = (
            sum(r.skill_overlap / max(len(r.system_skills + r.gpt_skills), 1) for r in skill_sets)
            / len(skill_sets) if skill_sets else 0
        )

        return {
            "accuracy": round(accuracy, 3),
            "avg_score_delta": round(avg_delta, 3),
            "score_aligned": f"{aligned}/{len(scored)}",
            "skill_agreement": round(skill_agreement, 3),
            "comparisons": [r.to_dict() for r in results],
            "total": len(results),
        }

    def _query_gpt(self, resume: str, jd: str) -> dict:
        """Query GPT for evaluation. Falls back to heuristic if no client."""
        if not self.llm_client:
            return self._heuristic_fallback(resume, jd)

        prompt = self._prompt_template.format(resume=resume, jd=jd)
        try:
            response = self.llm_client.chat.completions.create(
                model="gpt-4o-mini",
                messages=[{"role": "user", "content": prompt}],
                temperature=0.1,
                max_tokens=500,
            )
            content = response.choices[0].message.content.strip()
            # Extract JSON from potential markdown wrapping
            if "```json" in content:
                content = content.split("```json")[1].split("```")[0].strip()
            elif "```" in content:
                content = content.split("```")[1].split("```")[0].strip()
            return json.loads(content)
        except Exception as e:
            logger.warning("GPT query failed, falling back to heuristic: %s", e)
            return self._heuristic_fallback(resume, jd)

    def _heuristic_fallback(self, resume: str, jd: str) -> dict:
        """Simple keyword-based fallback when GPT isn't available."""
        resume_lower = resume.lower()
        jd_lower = jd.lower()

        # Extract words from JD
        jd_words = set(w for w in jd_lower.split() if len(w) > 3)
        resume_words = set(w for w in resume_lower.split() if len(w) > 3)

        common = jd_words & resume_words
        jd_skills_keywords = [
            "python", "tensorflow", "pytorch", "docker", "kubernetes", "sql",
            "react", "typescript", "node.js", "java", "go", "rust",
            "machine learning", "deep learning", "nlp", "computer vision",
        ]
        matched_skills = [s for s in jd_skills_keywords if s in resume_lower and s in jd_lower]
        missing_skills = [s for s in jd_skills_keywords if s in jd_lower and s not in resume_lower]

        overlap_pct = len(common) / len(jd_words) if jd_words else 0
        score = min(overlap_pct * 1.5, 1.0)

        return {
            "score": round(score, 2),
            "matched_skills": matched_skills[:8],
            "missing_skills": missing_skills[:8],
            "reasoning": f"Heuristic: {len(common)}/{len(jd_words)} words overlap",
        }
