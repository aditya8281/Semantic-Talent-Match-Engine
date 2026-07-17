"""
Offline AI enrichment for resumes and job descriptions.

Instead of regexing text against a hardcoded skill list at query time,
we use a local LLM to extract structured data ONCE per document and cache it.

This is called:
  - Once per resume at index build time → stored in SQLite
  - Once per JD at query time → cached in a dict (JDs are ephemeral)

The LLM extracts:
  - skills: atomic technical skills (PyTorch, Docker, Redis, Kafka)
  - concepts: broader knowledge areas (Machine Learning, Semantic Search, RAG)
  - domains: high-level fields (Artificial Intelligence, Backend Engineering)

Usage:
    enricher = ResumeEnricher()
    enricher.load_llm()                    # optional, falls back to pattern extraction
    result = enricher.enrich("resume text...")
    # → {"skills": [...], "concepts": [...], "domains": [...]}
"""

import json
import logging
import re
from typing import Optional

from app.analysis.ontology import ONTOLOGY, _ALL_CONCEPTS

logger = logging.getLogger(__name__)

# ── Pattern-based fallback (used when LLM not available) ────────────
# These patterns extract candidate phrases from text without any
# hardcoded skill list. The ontology validates at match time instead.

CONCEPT_PATTERNS = [
    # After "experience with/in/knowledge of"
    r"(?:experience|knowledge|expertise|background|proficiency|skill)\s+(?:with|in|of)\s+([\w\s,/&-]+?)(?:\.|,|\b(?:and|including|such as)\b)",
    # "Worked with/on/using X"
    r"(?:worked\s+(?:with|on|using)|proficient\s+in|familiar\s+with)\s+([\w\s,/&-]+?)(?:\.|,|\b(?:and|including)\b)",
    # Bullet points with tech
    r"(?:^|\n)\s*[-•*]\s*(?:Used|Built|Developed|Implemented|Designed|Created|Architected)\s+([\w\s,/&-]+?)(?:\.|$)",
]


def _extract_candidate_phrases(text: str) -> set[str]:
    """Extract potential skill/concept phrases without a hardcoded list."""
    found: set[str] = set()
    lower = text.lower()

    for pattern in CONCEPT_PATTERNS:
        for match in re.finditer(pattern, lower, re.IGNORECASE | re.MULTILINE):
            phrase = match.group(1).strip()
            # Clean and split multi-skill phrases
            parts = re.split(r'[,/&]', phrase)
            for part in parts:
                cleaned = part.strip()
                if len(cleaned) > 1 and len(cleaned) < 100:
                    found.add(cleaned)

    # Extract capitalized phrases (likely proper nouns = skills/tech)
    for match in re.finditer(r'\b([A-Z][a-z]+(?:\s*[A-Z][a-z]+)*)\b', text):
        phrase = match.group(0).strip()
        if len(phrase) > 1 and len(phrase) < 50 and phrase.lower() not in {'the', 'this', 'that', 'with', 'from'}:
            found.add(phrase)

    return found


class ResumeEnricher:
    """Extract structured skill/concept/domain data from text using LLM or pattern fallback."""

    def __init__(self, llm_explainer=None):
        self._llm = llm_explainer  # LocalLLMExplainer, optionally loaded
        self._cache: dict[int, dict] = {}  # text_hash → enrichment result

    def enrich(self, text: str) -> dict:
        """
        Extract structured data from resume or JD text.

        Returns:
            {"skills": [...], "concepts": [...], "domains": [...]}
        """
        text_hash = hash(text)
        cached = self._cache.get(text_hash)
        if cached is not None:
            return cached

        if self._llm and self._llm.is_loaded:
            result = self._llm_enrich(text)
        else:
            result = self._pattern_enrich(text)

        self._cache[text_hash] = result
        return result

    def _llm_enrich(self, text: str) -> dict:
        """Use local LLM to extract structured skill data."""
        prompt = (
            "Extract every technical skill, concept, and domain from this resume or job description. "
            "Return ONLY valid JSON with NO additional text.\n\n"
            "{\n"
            '  "skills": ["technical tools and libraries, e.g. PyTorch, Docker, FastAPI"],\n'
            '  "concepts": ["broader knowledge areas, e.g. Semantic Search, Machine Learning"],\n'
            '  "domains": ["high-level fields, e.g. Artificial Intelligence, Backend Engineering"]\n'
            "}\n\n"
            "If no skills are found, return empty arrays. Be thorough — extract everything technical.\n\n"
            "TEXT:\n"
            f"{text[:2000]}"
        )

        try:
            inputs = self._llm._tokenizer(prompt, return_tensors="pt", truncation=True, max_length=1024)
            outputs = self._llm._model.generate(
                **inputs,
                max_new_tokens=256,
                temperature=0.1,
                do_sample=True,
            )
            input_len = inputs["input_ids"].shape[1]
            response = self._llm._tokenizer.decode(
                outputs[0][input_len:], skip_special_tokens=True
            ).strip()

            # Parse JSON from response
            json_match = re.search(r'\{.*\}', response, re.DOTALL)
            if json_match:
                result = json.loads(json_match.group(0))
            else:
                result = self._pattern_enrich(text)

        except Exception as e:
            logger.warning("LLM enrichment failed, using pattern fallback: %s", e)
            result = self._pattern_enrich(text)

        # Normalize and deduplicate
        return self._normalize(result)

    def _pattern_enrich(self, text: str) -> dict:
        """Fallback: extract phrases and match against ontology concepts."""
        candidates = _extract_candidate_phrases(text)

        skills: list[str] = []
        concepts: list[str] = []
        domains: list[str] = []

        for phrase in candidates:
            pl = phrase.lower().strip()

            # Check against ontology leaf skills and concepts
            if pl in _ALL_CONCEPTS:
                # Determine if it's a domain-level concept
                if pl in ("artificial intelligence", "data science", "computer science", "machine learning"):
                    domains.append(phrase)
                    concepts.append(phrase)
                else:
                    skills.append(phrase)
                continue

            # Multi-word phrase that overlaps with ontology leaves
            words = set(pl.split())
            for ont_concept in _ALL_CONCEPTS:
                ont_words = set(ont_concept.split())
                if len(words) >= 1 and len(ont_words) >= 1:
                    overlap = len(words & ont_words)
                    if overlap >= min(len(words), len(ont_words)):
                        skills.append(phrase)
                        break

        return self._normalize({
            "skills": skills[:30],
            "concepts": concepts[:15],
            "domains": domains[:10],
        })

    @staticmethod
    def _normalize(result: dict) -> dict:
        """Deduplicate and normalize enrichment output."""
        seen: set[str] = set()
        for key in ("skills", "concepts", "domains"):
            items = result.get(key, [])
            deduped: list[str] = []
            for item in items:
                normalized = item.lower().strip().rstrip(".,;")
                if normalized not in seen and len(normalized) > 1:
                    # Re-capitalize properly
                    display = item.strip().rstrip(".,;")
                    # Keep acronyms uppercase, title-case everything else
                    if display.isupper() and len(display) <= 5:
                        normalized_display = display
                    else:
                        normalized_display = display[0].upper() + display[1:] if display else display
                    seen.add(normalized)
                    deduped.append(normalized_display)
            result[key] = deduped
        return result

    @staticmethod
    def merge_into_db(db, resume_id: str, enrichment: dict) -> None:
        """Store enrichment result in SQLite."""
        db.execute(
            """INSERT OR REPLACE INTO enriched_resumes
               (resume_id, skills_json, concepts_json, domains_json)
               VALUES (?, ?, ?, ?)""",
            (
                resume_id,
                json.dumps(enrichment.get("skills", [])),
                json.dumps(enrichment.get("concepts", [])),
                json.dumps(enrichment.get("domains", [])),
            ),
        )
        db.commit()

    @staticmethod
    def load_from_db(db, resume_id: str) -> dict | None:
        """Load enrichment from SQLite."""
        row = db.execute(
            "SELECT skills_json, concepts_json, domains_json FROM enriched_resumes WHERE resume_id = ?",
            (resume_id,),
        ).fetchone()
        if row is None:
            return None
        return {
            "skills": json.loads(row["skills_json"]),
            "concepts": json.loads(row["concepts_json"]),
            "domains": json.loads(row["domains_json"]),
        }

    @staticmethod
    def enrich_jd(jd_text: str, enricher=None) -> dict:
        """
        Enrich a job description (done once per query, cached in-memory).
        Returns concepts that the JD requires.
        """
        if enricher:
            return enricher.enrich(jd_text)
        return ResumeEnricher()._pattern_enrich(jd_text)


def enrich_all_resumes(db, enricher: "ResumeEnricher") -> int:
    """Enrich all resumes in the database that don't have enrichment data yet."""
    rows = db.execute(
        "SELECT id, cleaned_text FROM resumes WHERE cleaned_text IS NOT NULL AND cleaned_text != ''"
    ).fetchall()

    count = 0
    for row in rows:
        existing = ResumeEnricher.load_from_db(db, row["id"])
        if existing:
            continue
        enrichment = enricher.enrich(row["cleaned_text"])
        ResumeEnricher.merge_into_db(db, row["id"], enrichment)
        count += 1
        if count % 20 == 0:
            logger.info("Enriched %d/%d resumes", count, len(rows))

    return count
