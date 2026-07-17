"""
Structured resume parser.

Takes raw PDF-extracted text and segments it into sections (summary,
experience, education, skills, certifications, projects). Extracts
experience years and education level from parsed content.

Resumes have wildly varying formats — this uses heuristic section-header
detection rather than ML.
"""

import re
import logging
from datetime import date
from typing import Optional

logger = logging.getLogger(__name__)

# Section headers mapped to normalized keys.
# Ordered so that multi-word headers are checked before single-word ones
# (prevent "skills" matching inside "technical skills summary").
SECTION_PATTERNS: list[tuple[str, str]] = [
    (r"professional summary", "summary"),
    (r"professional experience", "experience"),
    (r"work experience", "experience"),
    (r"work history", "experience"),
    (r"employment history", "experience"),
    (r"relevant experience", "experience"),
    (r"technical skills", "skills"),
    (r"core competencies", "skills"),
    (r"key skills", "skills"),
    (r"skills & expertise", "skills"),
    (r"technical expertise", "skills"),
    (r"areas of expertise", "skills"),
    (r"education and training", "education"),
    (r"academic background", "education"),
    (r"certifications and licenses", "certifications"),
    (r"professional certifications", "certifications"),
    (r"key projects", "projects"),
    (r"personal projects", "projects"),
    (r"technical projects", "projects"),
    # Single-word — checked after multi-word
    (r"^summary$", "summary"),
    (r"^profile$", "summary"),
    (r"^experience$", "experience"),
    (r"^education$", "education"),
    (r"^skills$", "skills"),
    (r"^certifications$", "certifications"),
    (r"^projects$", "projects"),
]

# Date pattern: "Jan 2020 - Dec 2023", "2020-2023", "2020 - Present", etc.
DATE_PATTERN = re.compile(
    r"(?:"
    r"(?:jan(?:uary)?|feb(?:ruary)?|mar(?:ch)?|apr(?:il)?|may|jun(?:e)?|"
    r"jul(?:y)?|aug(?:ust)?|sep(?:tember)?|oct(?:ober)?|nov(?:ember)?|dec(?:ember)?)"
    r"\s+"
    r")?\d{4}\s*[-–—to]+\s*(?:(?:jan(?:uary)?|feb(?:ruary)?|mar(?:ch)?|apr(?:il)?|"
    r"may|jun(?:e)?|jul(?:y)?|aug(?:ust)?|sep(?:tember)?|oct(?:ober)?|nov(?:ember)?|"
    r"dec(?:ember)?)\s+)?(?:\d{4}|present|current|now)",
    re.IGNORECASE,
)

# Education levels, ordered by seniority
EDUCATION_LEVELS: list[tuple[str, set[str]]] = [
    ("phd", {"phd", "ph.d.", "doctorate", "doctor of", "d.phil"}),
    ("masters", {"ms", "m.s.", "m.s", "m.sc", "master", "masters", "master of",
                  "mba", "m.b.a.", "meng", "m.eng"}),
    ("bachelors", {"bs", "b.s.", "b.s", "b.sc", "bachelor", "bachelors",
                   "bachelor of", "ba", "b.a.", "be", "b.e.", "b.tech"}),
    ("associate", {"associate", "a.s.", "a.a."}),
    ("diploma", {"diploma", "certificate", "bootcamp"}),
]


class ResumeParser:
    """Segment raw resume text into sections and extract metadata."""

    # Compiled patterns for section header detection (line-start anchored)
    _compiled_section_patterns: list[tuple[re.Pattern, str]] = [
        (re.compile(rf"^{p}", re.IGNORECASE | re.MULTILINE), key)
        for p, key in SECTION_PATTERNS
    ]

    @classmethod
    def parse(cls, text: str) -> dict:
        """
        Parse a resume's raw text into structured sections + metadata.

        Returns:
            {
                "raw_text": str,
                "sections": dict[str, str],  # {summary: ..., experience: ..., ...}
                "experience_years": float | None,
                "education_level": str | None,  # "phd" | "masters" | "bachelors" | ...
                "education_field": str | None,
                "has_degree": bool,
            }
        """
        if not text or not text.strip():
            return cls._empty_result()

        sections = cls._split_sections(text)
        exp_years = cls._extract_experience_years(sections.get("experience", ""))
        edu_level, edu_field = cls._extract_education(sections.get("education", ""))

        return {
            "raw_text": text,
            "sections": sections,
            "experience_years": exp_years,
            "education_level": edu_level,
            "education_field": edu_field,
            "has_degree": edu_level is not None and edu_level != "diploma",
        }

    @classmethod
    def _empty_result(cls) -> dict:
        return {
            "raw_text": "",
            "sections": {},
            "experience_years": None,
            "education_level": None,
            "education_field": None,
            "has_degree": False,
        }

    @classmethod
    def _split_sections(cls, text: str) -> dict[str, str]:
        """
        Split text by section headers. Everything before the first known
        header is treated as summary/prologue. Returns dict keyed by
        normalized section name.
        """
        text = text.strip()
        # Find all section header matches with their positions
        matches: list[tuple[int, str, str]] = []  # (start_pos, key, raw_header)
        for pattern, key in cls._compiled_section_patterns:
            for m in pattern.finditer(text):
                raw = m.group(0).strip()
                matches.append((m.start(), key, raw))

        if not matches:
            # No headers found — everything goes into "summary"
            return {"summary": text}

        # Sort by position, deduplicate by key (first occurrence wins)
        matches.sort(key=lambda x: x[0])
        seen_keys: set[str] = set()
        deduped: list[tuple[int, str, str]] = []
        for pos, key, raw in matches:
            if key not in seen_keys:
                seen_keys.add(key)
                deduped.append((pos, key, raw))
            # If same key appears closer, use the earlier one

        sections: dict[str, str] = {}

        # Everything before first header → summary
        first_pos = deduped[0][0]
        preamble = text[:first_pos].strip()
        if preamble:
            sections["summary"] = preamble

        # Content between headers
        for i, (pos, key, _) in enumerate(deduped):
            next_pos = deduped[i + 1][0] if i + 1 < len(deduped) else len(text)
            content = text[pos:next_pos].strip()
            # Remove the header line itself from content
            lines = content.split("\n")
            if lines:
                # First line IS the header — skip it
                content = "\n".join(lines[1:]).strip()
            sections.setdefault(key, "")
            if sections[key]:
                sections[key] += "\n" + content
            else:
                sections[key] = content

        return sections

    @classmethod
    def _extract_experience_years(cls, experience_text: str) -> Optional[float]:
        """
        Parse date ranges from experience section and estimate total years.

        Handles:
        - "Jan 2020 - Dec 2023" → 3.0
        - "2020-2023" → 3.0
        - "2020 - Present" → uses current year (2026)
        - Multiple roles → sum durations
        """
        if not experience_text:
            return None

        ranges = DATE_PATTERN.findall(experience_text)
        if not ranges:
            return None

        total_years = 0.0
        for date_str in ranges:
            years = cls._parse_date_range(date_str)
            if years is not None:
                total_years += years

        # Cap at 0.25 minimum (3 months — probably noise) or 50 max
        if total_years < 0.25:
            return None

        return round(min(total_years, 50.0), 1)

    @classmethod
    def _parse_date_range(cls, date_str: str) -> Optional[float]:
        """Parse a date range string into years. Returns None if unparseable."""
        # Normalize separators and "present"
        normalized = re.sub(r"[-–—]+", " - ", date_str)
        normalized = re.sub(r"\s+", " ", normalized.strip())

        parts = re.split(r"\s+[-–—to]+\s+", normalized)
        if len(parts) != 2:
            return None

        start_str, end_str = parts

        start_year = cls._extract_year(start_str)
        if start_year is None:
            return None

        # Check for "present" / "current" / "now"
        if re.search(r"(present|current|now)", end_str, re.IGNORECASE):
            end_year = date.today().year
            # If start is this year too, default to 0.5
            if end_year == start_year:
                return 0.5
        else:
            end_year = cls._extract_year(end_str)
            if end_year is None:
                return None

        duration = end_year - start_year
        return max(duration, 0.0)

    @staticmethod
    def _extract_year(s: str) -> Optional[int]:
        """Extract a 4-digit year from a string."""
        years = re.findall(r"\b(19\d\d|20\d\d)\b", s)
        if years:
            return int(years[0])
        return None

    @staticmethod
    def _extract_education(edu_text: str) -> tuple[Optional[str], Optional[str]]:
        """
        Extract highest education level and field from education section text.

        Returns:
            (level: "phd" | "masters" | "bachelors" | "associate" | "diploma" | None,
             field: str such as "Computer Science" or None)
        """
        if not edu_text:
            return None, None

        lower = edu_text.lower()

        # Detect level — return highest match
        level = None
        for level_name, keywords in EDUCATION_LEVELS:
            for kw in keywords:
                if re.search(rf"\b{re.escape(kw)}\b", lower):
                    level = level_name
                    break
            if level:
                break

        # Detect field — common patterns like "in Computer Science", "of Science"
        field_patterns = [
            r"(?:in|of)\s+([A-Za-z\s&]+?)(?:\s*[-,]|\s*$)",
            r"(?:b\.?s\.?|b\.?a\.?|m\.?s\.?|m\.?a\.?|ph\.?d)\s+(?:in\s+)?([A-Za-z\s&]+)",
            r"(?:bachelor|master|doctor)\s+(?:of\s+)?([A-Za-z\s&]+)",
        ]
        field = None
        for pat in field_patterns:
            m = re.search(pat, edu_text)
            if m:
                candidate = m.group(1).strip().strip(",").strip("-")
                if candidate and len(candidate) > 2 and len(candidate) < 80:
                    field = candidate
                    break

        return level, field
