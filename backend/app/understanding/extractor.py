"""
AIExtractor: transforms raw resume text into a StructuredProfile.

Two extraction paths:
  1. LLM-based (preferred) — runs Qwen2.5-1.5B-Instruct with a structured
     extraction prompt. Returns JSON parsed into a StructuredProfile.
  2. Pattern-based fallback (when LLM unavailable) — regex + KG entity
     expansion for section detection + entity extraction.

The profile is cached in SQLite after first extraction. The LLM is called
ONCE per resume, never again.
"""

from __future__ import annotations

import hashlib
import json
import logging
import re
from typing import Any

from app.analysis.knowledge_graph import expand_entity
from app.understanding.schemas import (
    CandidatePersona,
    EducationInfo,
    ExperienceInfo,
    InferredConcept,
    SectionInfo,
    StructuredProfile,
    TypedEntity,
)

logger = logging.getLogger(__name__)


# ── Prompt for LLM-based extraction ──────────────────────────────────────
EXTRACTION_PROMPT = """You are a resume understanding AI. Extract structured information from the resume text below.

Output ONLY valid JSON with these fields. Use null when information is not found.
Use lowercase for all values.

{
  "sections": [
    {
      "heading": "section heading text",
      "type": "one of: research|project|experience|education|skills|leadership|achievements|publications|certifications|hackathons|open_source|awards|volunteering|languages|interests|summary|other",
      "content": "full text of that section"
    }
  ],
  "entities": {
    "skill": ["python", ...],
    "language": ["python", "javascript", ...],
    "framework": ["pytorch", "react", ...],
    "library": ["numpy", "pandas", ...],
    "technique": ["cnn", "transformer", ...],
    "domain": ["computer vision", "nlp", ...],
    "tool": ["docker", "git", ...],
    "platform": ["aws", "gcp", ...],
    "database": ["postgresql", "redis", ...],
    "cloud": ["aws", "gcp", ...],
    "concept": ["machine learning", ...],
    "paradigm": ["agile", "tdd", ...],
    "protocol": ["http", "grpc", ...],
    "hardware": ["gpu", "tpu", ...]
  },
  "education": {
    "level": "bachelors|masters|phd|mba|diploma|high_school|null",
    "field": "computer science" or null,
    "institution": "mit" or null,
    "has_degree": true or false or null
  },
  "experience": {
    "years": 3 or null,
    "exp_type": "research|industry|academic|startup|null",
    "seniority": "entry|mid|senior|lead|principal|null",
    "roles": ["software engineer", ...],
    "companies": ["google", ...]
  },
  "persona": {
    "primary_role": "ai engineer" or null,
    "secondary_roles": ["backend engineer", "ml researcher", ...],
    "experience_level": "entry|mid|senior|lead|principal|null",
    "core_domains": ["machine learning", "information retrieval", ...],
    "strengths": ["research", "system design", "backend", ...],
    "career_focus": ["applied ai", "developer tools", ...]
  },
  "soft_skills": ["teamwork", "leadership", ...],
  "achievements": ["best paper award", ...],
  "research_topics": ["computer vision", "semantic segmentation", ...],
  "publications": ["paper title 1", ...],
  "leadership_roles": ["team lead", "project manager", ...]
}

Rules:
1. Only extract what is explicitly stated or clearly implied in the text
2. Do NOT add information that isn't in the resume
3. Use lowercase for all values
4. Set fields to null or empty lists when not found
5. Section types must come from the allowed list above
6. For entities, put each skill/technology in its specific type bucket, not "skill"
7. "skill" bucket is for general skills that don't fit other categories

=== RESUME START ===
{text}
=== END ===

JSON:"""


# ── Section-detection patterns (fallback when LLM unavailable) ───────────
SECTION_HEADINGS: list[tuple[re.Pattern, str]] = [
    (re.compile(r"(?i)\b(education|academic background|qualifications?)\b"), "education"),
    (re.compile(r"(?i)\b(experience|work experience|employment|professional experience|career)\b"), "experience"),
    (re.compile(r"(?i)\b(skills?|technical skills|core competencies|expertise)\b"), "skills"),
    (re.compile(r"(?i)\b(projects?|academic projects|personal projects|side projects)\b"), "project"),
    (re.compile(r"(?i)\b(research|research experience|research interests?)\b"), "research"),
    (re.compile(r"(?i)\b(publications?|papers?|published works?)\b"), "publications"),
    (re.compile(r"(?i)\b(certifications?|certificates?|licenses?)\b"), "certifications"),
    (re.compile(r"(?i)\b(leadership|leadership experience|positions of responsibility)\b"), "leadership"),
    (re.compile(r"(?i)\b(achievements?|awards?|honors?|honours?)\b"), "achievements"),
    (re.compile(r"(?i)\b(hackathons?)\b"), "hackathons"),
    (re.compile(r"(?i)\b(open[- ]?source|open source contributions?)\b"), "open_source"),
    (re.compile(r"(?i)\b(volunteer|volunteering|community)\b"), "volunteering"),
    (re.compile(r"(?i)\b(languages?)\b"), "languages"),
    (re.compile(r"(?i)\b(interests?|hobbies?)\b"), "interests"),
    (re.compile(r"(?i)\b(summary|profile|about me|objective)\b"), "summary"),
]


class AIExtractor:
    """
    Extract structured candidate knowledge from resume text.

    Uses LLM when available, falls back to pattern-based extraction.
    """

    def __init__(self, llm=None):
        """
        Args:
            llm: Optional LLM instance with .explain() or compatible interface.
                  If None, uses pattern-based fallback only.
        """
        self._llm = llm

    @property
    def is_available(self) -> bool:
        return self._llm is not None

    def extract(self, text: str) -> StructuredProfile:
        """Extract a structured profile from raw resume text."""
        text_hash = hashlib.sha256(text.encode()).hexdigest()[:16]

        if self._llm:
            try:
                profile = self._extract_with_llm(text, text_hash)
                if profile:
                    return profile
            except Exception as exc:
                logger.warning("LLM extraction failed, falling back to patterns: %s", exc)

        return self._extract_with_patterns(text, text_hash)

    def _extract_with_llm(self, text: str, text_hash: str) -> StructuredProfile | None:
        """Use local LLM to extract structured profile."""
        prompt = EXTRACTION_PROMPT.format(text=text[:8000])  # cap input

        try:
            # The LLM.explain() may return a dict with 'explanation' field
            # We use a simpler generate approach
            result = self._llm_generate(prompt)
            if not result:
                return None

            data = self._parse_llm_output(result)
            if not data:
                return None

            return self._llm_output_to_profile(data, text_hash)
        except Exception as exc:
            logger.warning("LLM extraction error: %s", exc)
            return None

    def _llm_generate(self, prompt: str) -> str | None:
        """Generate text using the local LLM."""
        if not self._llm:
            return None

        # Support two LLM interfaces:
        # 1. LocalLLMExplainer (has _tokenizer and _model)
        # 2. Any object with a generate() method
        if hasattr(self._llm, "_tokenizer") and hasattr(self._llm, "_model"):
            tokenizer = self._llm._tokenizer
            model = self._llm._model
            import torch
            inputs = tokenizer(prompt, return_tensors="pt", truncation=True, max_length=2048)
            with torch.no_grad():
                outputs = model.generate(
                    **inputs,
                    max_new_tokens=1024,
                    temperature=0.1,
                    do_sample=True,
                )
            input_len = inputs["input_ids"].shape[1]
            response = tokenizer.decode(outputs[0][input_len:], skip_special_tokens=True)
            return response.strip()
        elif hasattr(self._llm, "generate"):
            return self._llm.generate(prompt)

        return None

    def _parse_llm_output(self, text: str) -> dict | None:
        """Extract JSON from LLM output (handles markdown fences etc.)."""
        # Try to find JSON block
        json_match = re.search(r"```(?:json)?\s*\n?(\{.*?\})\n?```", text, re.DOTALL)
        if json_match:
            text = json_match.group(1)

        # Find first { and last }
        start = text.find("{")
        end = text.rfind("}")
        if start == -1 or end == -1 or end <= start:
            logger.warning("No JSON object found in LLM output")
            return None

        json_str = text[start : end + 1]
        try:
            return json.loads(json_str)
        except json.JSONDecodeError as exc:
            logger.warning("Failed to parse LLM JSON: %s", exc)
            return None

    def _llm_output_to_profile(self, data: dict, text_hash: str) -> StructuredProfile:
        """Convert LLM JSON output to StructuredProfile."""
        # Parse sections
        sections = []
        for s in data.get("sections", []):
            heading = s.get("heading", "")
            stype = s.get("type", "other")
            content = s.get("content", "")
            sections.append(
                SectionInfo(heading=heading, type=stype, content=content, confidence=0.9)
            )

        # Parse entities (grouped by type)
        entities: dict[str, list[TypedEntity]] = {}
        for etype in ["skill", "language", "framework", "library", "technique",
                       "domain", "tool", "platform", "database", "cloud",
                       "concept", "paradigm", "protocol", "hardware"]:
            names = data.get("entities", {}).get(etype, [])
            if isinstance(names, list):
                entities[etype] = [
                    TypedEntity(name=n.lower(), type=etype) for n in names if n
                ]

        # Parse education
        edu_data = data.get("education") or {}
        education = EducationInfo(
            level=edu_data.get("level"),
            field=edu_data.get("field"),
            institution=edu_data.get("institution"),
            has_degree=edu_data.get("has_degree"),
        )

        # Parse experience
        exp_data = data.get("experience") or {}
        experience = ExperienceInfo(
            years=exp_data.get("years"),
            exp_type=exp_data.get("exp_type"),
            seniority=exp_data.get("seniority"),
            roles=exp_data.get("roles", []),
            companies=exp_data.get("companies", []),
        )

        # Parse persona
        persona_data = data.get("persona") or {}
        persona = CandidatePersona(
            primary_role=persona_data.get("primary_role"),
            secondary_roles=persona_data.get("secondary_roles", []),
            experience_level=persona_data.get("experience_level"),
            core_domains=persona_data.get("core_domains", []),
            strengths=persona_data.get("strengths", []),
            career_focus=persona_data.get("career_focus", []),
            confidence=0.85 if persona_data.get("primary_role") else 0.5,
        )

        return StructuredProfile(
            sections=sections,
            entities=entities,
            persona=persona,
            education=education,
            experience=experience,
            soft_skills=data.get("soft_skills", []),
            achievements=data.get("achievements", []),
            research_topics=data.get("research_topics", []),
            publications=data.get("publications", []),
            leadership_roles=data.get("leadership_roles", []),
            raw_text_hash=text_hash,
        )

    # ── Pattern-based fallback ──────────────────────────────────────────

    def _extract_with_patterns(self, text: str, text_hash: str) -> StructuredProfile:
        """Pattern-based extraction when LLM isn't available."""
        sections = self._detect_sections(text)
        entity_names = expand_entity(text)

        # Categorize entities by type from KG
        from app.analysis.knowledge_graph import get_type
        entities: dict[str, list[TypedEntity]] = {}
        for name in entity_names:
            etype = get_type(name) or "other"
            entities.setdefault(etype, []).append(
                TypedEntity(name=name, type=etype)
            )

        # Education from parser
        education = self._extract_education_fallback(text)

        # Experience from parser
        experience = self._extract_experience_fallback(text)

        # Infer persona from entities + sections
        persona = self._infer_persona(entities, experience)

        return StructuredProfile(
            sections=sections,
            entities=entities,
            persona=persona,
            education=education,
            experience=experience,
            soft_skills=self._extract_soft_skills(text),
            raw_text_hash=text_hash,
        )

    @staticmethod
    def _infer_persona(entities: dict, experience: ExperienceInfo) -> CandidatePersona:
        """Infer candidate persona from extracted entities + experience (fallback path)."""
        all_entity_names = []
        for ent_list in entities.values():
            all_entity_names.extend(e.name.lower() for e in ent_list)
        entity_set = set(all_entity_names)

        DOMAIN_KEYWORDS = {
            "machine learning": {"machine learning", "deep learning", "neural network", "pytorch", "tensorflow", "keras", "scikit-learn"},
            "nlp": {"nlp", "natural language processing", "transformers", "bert", "gpt", "llm", "text classification", "ner"},
            "computer vision": {"computer vision", "image classification", "object detection", "opencv", "yolo", "cnn"},
            "backend": {"fastapi", "django", "flask", "spring", "node.js", "postgresql", "redis", "api"},
            "frontend": {"react", "angular", "vue", "css", "javascript", "typescript", "html"},
            "data engineering": {"spark", "kafka", "airflow", "etl", "pipeline", "big data", "hadoop"},
            "devops": {"docker", "kubernetes", "terraform", "ci/cd", "aws", "gcp", "azure"},
            "data science": {"data science", "analytics", "statistics", "data visualization", "sql", "r"},
            "security": {"security", "penetration testing", "vulnerability", "oauth", "encryption"},
            "mobile": {"android", "kotlin", "swift", "ios", "react native", "flutter"},
        }

        domain_scores = {}
        for domain, keywords in DOMAIN_KEYWORDS.items():
            matches = entity_set & keywords
            if matches:
                domain_scores[domain] = len(matches)
        top_domains = sorted(domain_scores, key=domain_scores.get, reverse=True)

        ROLE_MAP = {
            ("machine learning", "nlp"): "AI Engineer",
            ("machine learning", "computer vision"): "AI Engineer",
            ("machine learning",): "ML Engineer",
            ("nlp", "machine learning"): "NLP Engineer",
            ("backend",): "Backend Engineer",
            ("frontend",): "Frontend Engineer",
            ("backend", "frontend"): "Full Stack Engineer",
            ("data engineering",): "Data Engineer",
            ("devops",): "DevOps Engineer",
            ("data science",): "Data Scientist",
            ("security",): "Security Engineer",
            ("mobile",): "Mobile Developer",
        }
        primary_role = None
        for key, role in ROLE_MAP.items():
            if all(d in top_domains for d in key):
                primary_role = role
                break

        primary_domains = set(k for k, v in ROLE_MAP.items() if v == primary_role)
        primary_domain_flat = set()
        for k in primary_domains:
            primary_domain_flat.update(k)
        secondary_roles = []
        for d in top_domains[:3]:
            if d not in primary_domain_flat:
                for key, role in ROLE_MAP.items():
                    if key == (d,) or (len(key) == 1 and key[0] == d):
                        secondary_roles.append(role)
                        break

        exp_level = experience.seniority or "mid"
        core_domains = [d.replace("_", " ").title() for d in top_domains[:4]]

        if domain_scores:
            max_score = max(domain_scores.values())
            strengths = [
                d.replace("_", " ").title()
                for d, s in domain_scores.items()
                if s >= max_score * 0.7
            ][:4]
        else:
            strengths = []

        confidence = min(0.5 + len(strengths) * 0.1, 0.85)

        return CandidatePersona(
            primary_role=primary_role,
            secondary_roles=secondary_roles[:3],
            experience_level=exp_level,
            core_domains=core_domains[:4],
            strengths=strengths,
            career_focus=core_domains[:2],
            confidence=round(confidence, 2),
        )

    def _detect_sections(self, text: str) -> list[SectionInfo]:
        """Detect sections in resume text using pattern matching."""
        lines = text.split("\n")
        detected: list[SectionInfo] = []
        current_type = "other"
        current_content: list[str] = []
        current_heading = ""

        def flush():
            if current_content:
                content = "\n".join(current_content).strip()
                if content:
                    detected.append(
                        SectionInfo(
                            heading=current_heading,
                            type=current_type,
                            content=content,
                            confidence=0.7,
                        )
                    )

        for line in lines:
            stripped = line.strip()
            if not stripped:
                continue

            matched = False
            for pattern, stype in SECTION_HEADINGS:
                if pattern.match(stripped):
                    flush()
                    current_type = stype
                    current_heading = stripped
                    current_content = []
                    matched = True
                    break

            if not matched:
                # Detect "Projects" or "Experience" by standalone short lines
                if (
                    len(stripped) < 40
                    and stripped[0].isupper()
                    and not stripped.endswith(".")
                    and not stripped.endswith(":")
                ):
                    lower = stripped.lower().rstrip(":")
                    known_sections = {
                        "experience": "experience",
                        "work experience": "experience",
                        "projects": "project",
                        "project": "project",
                        "education": "education",
                        "skills": "skills",
                        "technical skills": "skills",
                        "research": "research",
                        "research experience": "research",
                        "publications": "publications",
                        "leadership": "leadership",
                        "achievements": "achievements",
                        "awards": "achievements",
                        "certifications": "certifications",
                        "hackathons": "hackathons",
                        "open source": "open_source",
                        "volunteering": "volunteering",
                        "languages": "languages",
                        "interests": "interests",
                        "summary": "summary",
                        "professional summary": "summary",
                    }
                    if lower in known_sections:
                        flush()
                        current_type = known_sections[lower]
                        current_heading = stripped
                        current_content = []
                        matched = True

            if not matched:
                current_content.append(stripped)

        flush()
        return detected

    def _extract_education_fallback(self, text: str) -> EducationInfo:
        """Extract education from text using patterns."""
        lower = text.lower()

        # Degree level detection
        degree_map = [
            (r"\bph\.?d\.?\b|\bdoctorate\b", "phd"),
            (r"\bmaster(?:'s)?\b|\bm\.?\s*sc\.?\b|\bm\.?\s*eng\.?\b|\bms\b|\bma\b|\bmtech\b", "masters"),
            (r"\bbachelor(?:'s)?\b|\bb\.?\s*sc\.?\b|\bb\.?\s*eng\.?\b|\bb\.?\s*tech\b|\bba\b|\bbba\b|\bb\.?\s*a\b", "bachelors"),
            (r"\bmba\b", "mba"),
            (r"\bdiploma\b", "diploma"),
            (r"\bhigh\s*school\b|\bsecondary\b", "high_school"),
        ]

        level = None
        for pattern, lvl in degree_map:
            if re.search(pattern, lower):
                level = lvl
                break

        # Institution detection
        institutions = [
            (r"\biit\s+(?:[a-z]+\s+)*[a-z]+\b", "IIT"),
            (r"\bnit\s+(?:[a-z]+\s+)*[a-z]+\b", "NIT"),
            (r"\bbits\s+(?:pilani|hyderabad|goa)\b", "BITS"),
            (r"\biiit\b", "IIIT"),
            (r"\bmit\b|\bmassachusetts\s+institute\b", "MIT"),
            (r"\b(stanford)\b", "Stanford"),
            (r"\b(berkeley|uc berkeley|university of california)\b", "UC Berkeley"),
            (r"\b(carnegie mellon|cmu)\b", "CMU"),
            (r"\b(oxford|cambridge)\b", "Oxford/Cambridge"),
            (r"\b(harvard)\b", "Harvard"),
        ]

        institution = None
        for pattern, inst_name in institutions:
            match = re.search(pattern, lower)
            if match:
                institution = inst_name.lower()
                break

        # Field detection
        fields = [
            r"\bcomputer\s+science\b", r"\bcomputer\s+engineering\b",
            r"\belectrical\s+engineering\b", r"\bdata\s+science\b",
            r"\bmathematics?\b", r"\bphysics\b",
            r"\binformation\s+technology\b", r"\bmechanical\s+engineering\b",
            r"\belectronics\b", r"\bai\b|\bartificial\s+intelligence\b",
        ]
        field = None
        for pat in fields:
            if re.search(pat, lower):
                field = re.search(pat, lower).group().lower()
                break

        return EducationInfo(
            level=level,
            field=field,
            institution=institution,
            has_degree=level is not None,
        )

    def _extract_experience_fallback(self, text: str) -> ExperienceInfo:
        """Extract experience from text using patterns."""
        lower = text.lower()

        # Years of experience
        year_patterns = [
            r"(\d+)\s*\+\s*years?\s+of\s+(experience|hands-on)",
            r"(\d+)\s*[-–to]+\s*(\d+)\s*years?\s+of\s+experience",
            r"(\d+)\s*\+\s*years?\s+experience",
            r"minimum\s+of\s+(\d+)\s*years?",
            r"at\s+least\s+(\d+)\s*years?",
        ]
        years = None
        for pat in year_patterns:
            match = re.search(pat, lower)
            if match:
                groups = match.groups()
                if len(groups) > 1:
                    years = max(int(g) for g in groups if g and g.isdigit())
                else:
                    years = int(groups[0])
                break

        # Seniority
        seniority_map = [
            (r"\bprincipal\b|\bstaff\b|\bfellow\b|\bdistinguished\b", "principal"),
            (r"\bsenior\b|\bsr\.?\b|\blead\b|\bhead\b", "senior"),
            (r"\bmid[\s-]?level\b|\bintermediate\b", "mid"),
            (r"\bjunior\b|\bjr\.?\b|\bentry\b|\bassociate\b|\bgraduate\b", "entry"),
        ]
        seniority = None
        for pattern, level in seniority_map:
            if re.search(pattern, lower):
                seniority = level
                break

        # Experience type
        exp_type = None
        if re.search(r"\bresearch\b", lower):
            exp_type = "research"
        elif re.search(r"\bstartup\b", lower):
            exp_type = "startup"
        elif re.search(r"\bacademic\b", lower):
            exp_type = "academic"
        elif re.search(r"\bindustry\b", lower):
            exp_type = "industry"

        return ExperienceInfo(
            years=years,
            exp_type=exp_type,
            seniority=seniority,
        )

    def _extract_soft_skills(self, text: str) -> list[str]:
        """Detect soft skills from text."""
        soft_skills = [
            "leadership", "teamwork", "communication", "problem solving",
            "critical thinking", "time management", "project management",
            "collaboration", "adaptability", "creativity", "analytical",
            "attention to detail", "organization", "mentoring",
        ]
        lower = text.lower()
        found = []
        for skill in soft_skills:
            if skill in lower:
                found.append(skill)
        return found
