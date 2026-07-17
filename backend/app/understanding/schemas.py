"""
StructuredProfile: the output of the AI Understanding layer.

Transforms raw resume text into structured candidate knowledge:
  - Typed entities (language, framework, domain, technique, tool, …)
  - AI-detected sections (research, project, leadership, hackathon, …)
  - Education & experience parsed into structured fields
  - Inferred concepts (e.g. "Information Retrieval" from BM25 + FAISS)

This replaces the old flat skill-list enrichment. Every downstream component
(skill judge, experience judge, project judge, …) reads from this profile.
"""

from __future__ import annotations

from typing import Any


# ── Entity types ──────────────────────────────────────────────────────────
# Ordered by how the UI should display them
ENTITY_TYPES = [
    "skill",
    "language",
    "framework",
    "library",
    "technique",
    "domain",
    "tool",
    "platform",
    "database",
    "cloud",
    "concept",
    "paradigm",
    "protocol",
    "standard",
    "hardware",
    "other",
]

# ── Section types ─────────────────────────────────────────────────────────
SECTION_TYPES = [
    "research",
    "project",
    "experience",
    "education",
    "skills",
    "leadership",
    "achievements",
    "publications",
    "certifications",
    "hackathons",
    "open_source",
    "awards",
    "volunteering",
    "languages",
    "interests",
    "summary",
    "other",
]


class EducationInfo:
    """Parsed education entry from a resume."""

    __slots__ = ("level", "field", "institution", "tier", "has_degree")

    def __init__(
        self,
        level: str | None = None,
        field: str | None = None,
        institution: str | None = None,
        tier: str | None = None,
        has_degree: bool | None = None,
    ):
        self.level = level  # high_school | bachelors | masters | phd | mba | diploma
        self.field = field
        self.institution = institution
        self.tier = tier  # tier1 | tier2 | tier3 | unknown
        self.has_degree = has_degree

    def to_dict(self) -> dict:
        return {s: getattr(self, s) for s in self.__slots__}

    @classmethod
    def from_dict(cls, d: dict) -> EducationInfo:
        return cls(**{k: d.get(k) for k in cls.__slots__})


class ExperienceInfo:
    """Parsed experience summary."""

    __slots__ = ("years", "exp_type", "seniority", "roles", "companies")

    def __init__(
        self,
        years: float | None = None,
        exp_type: str | None = None,  # research | industry | academic | startup
        seniority: str | None = None,  # entry | mid | senior | lead | principal
        roles: list[str] | None = None,
        companies: list[str] | None = None,
    ):
        self.years = years
        self.exp_type = exp_type
        self.seniority = seniority
        self.roles = roles or []
        self.companies = companies or []

    def to_dict(self) -> dict:
        return {s: getattr(self, s) for s in self.__slots__}

    @classmethod
    def from_dict(cls, d: dict) -> ExperienceInfo:
        return cls(**{k: d.get(k) for k in cls.__slots__})


class TypedEntity:
    """
    A single entity extracted from the resume with its type and context.

    Examples:
        TypedEntity("python", "language", "Used for ML pipelines")
        TypedEntity("pytorch", "framework", "Built research models")
        TypedEntity("computer vision", "domain", "Research focus")
    """

    __slots__ = ("name", "type", "context", "confidence")

    def __init__(
        self,
        name: str,
        type: str,
        context: str | None = None,
        confidence: float = 1.0,
    ):
        self.name = name
        self.type = type
        self.context = context
        self.confidence = confidence

    def to_dict(self) -> dict:
        return {s: getattr(self, s) for s in self.__slots__}

    @classmethod
    def from_dict(cls, d: dict) -> TypedEntity:
        return cls(
            name=d["name"],
            type=d.get("type", "other"),
            context=d.get("context"),
            confidence=d.get("confidence", 1.0),
        )

    def __repr__(self) -> str:
        return f"TypedEntity({self.name}, {self.type})"


class SectionInfo:
    """An AI-detected section within the resume."""

    __slots__ = ("heading", "type", "content", "confidence")

    def __init__(
        self,
        heading: str,
        type: str,
        content: str,
        confidence: float = 1.0,
    ):
        self.heading = heading
        self.type = type  # one of SECTION_TYPES
        self.content = content
        self.confidence = confidence

    def to_dict(self) -> dict:
        return {s: getattr(self, s) for s in self.__slots__}

    @classmethod
    def from_dict(cls, d: dict) -> SectionInfo:
        return cls(**{k: d.get(k) for k in cls.__slots__})


class CandidatePersona:
    """
    High-level persona classification of a candidate.

    Describes who the candidate IS rather than what they know.
    Used for role-level matching instead of skill-level matching.

    Args:
        primary_role: Best single role (e.g. "AI Engineer", "Backend Engineer")
        secondary_roles: Other roles they could fill
        experience_level: entry | mid | senior | lead | principal
        core_domains: Main technical domains (ML, Backend, NLP, ...)
        strengths: Strongest areas (Research, System Design, ...)
        career_focus: Apparent focus areas (Applied AI, Dev Tools, ...)
        confidence: Overall confidence in this persona (0-1)
    """

    __slots__ = (
        "primary_role",
        "secondary_roles",
        "experience_level",
        "core_domains",
        "strengths",
        "career_focus",
        "confidence",
    )

    def __init__(
        self,
        primary_role: str | None = None,
        secondary_roles: list[str] | None = None,
        experience_level: str | None = None,
        core_domains: list[str] | None = None,
        strengths: list[str] | None = None,
        career_focus: list[str] | None = None,
        confidence: float = 0.5,
    ):
        self.primary_role = primary_role
        self.secondary_roles = secondary_roles or []
        self.experience_level = experience_level
        self.core_domains = core_domains or []
        self.strengths = strengths or []
        self.career_focus = career_focus or []
        self.confidence = confidence

    def to_dict(self) -> dict:
        return {s: getattr(self, s) for s in self.__slots__}

    @classmethod
    def from_dict(cls, d: dict) -> CandidatePersona:
        return cls(**{k: d.get(k) for k in cls.__slots__})


class InferredConcept:
    """
    A concept inferred from specific entities in the resume.

    Example: resume mentions FAISS, BM25, Hybrid Search, Cross Encoder
             → InferredConcept("Information Retrieval", 0.97,
                               ["FAISS", "BM25", "Hybrid Search", "Cross Encoder"])
    """

    __slots__ = ("name", "confidence", "evidence")

    def __init__(self, name: str, confidence: float, evidence: list[str] | None = None):
        self.name = name
        self.confidence = confidence
        self.evidence = evidence or []

    def to_dict(self) -> dict:
        return {s: getattr(self, s) for s in self.__slots__}

    @classmethod
    def from_dict(cls, d: dict) -> InferredConcept:
        return cls(**{k: d.get(k) for k in cls.__slots__})


class StructuredProfile:
    """
    Complete structured understanding of a candidate from their resume.

    Produced once per resume by the AI Understanding layer and cached in SQLite.
    All downstream judges read from this profile instead of parsing raw text.
    """

    __slots__ = (
        "sections",
        "entities",
        "inferred_concepts",
        "persona",
        "education",
        "experience",
        "soft_skills",
        "achievements",
        "research_topics",
        "publications",
        "leadership_roles",
        "raw_text_hash",
    )

    def __init__(
        self,
        sections: list[SectionInfo] | None = None,
        entities: dict[str, list[TypedEntity]] | None = None,
        inferred_concepts: list[InferredConcept] | None = None,
        persona: CandidatePersona | None = None,
        education: EducationInfo | None = None,
        experience: ExperienceInfo | None = None,
        soft_skills: list[str] | None = None,
        achievements: list[str] | None = None,
        research_topics: list[str] | None = None,
        publications: list[str] | None = None,
        leadership_roles: list[str] | None = None,
        raw_text_hash: str | None = None,
    ):
        self.sections = sections or []
        self.entities = entities or {}
        self.inferred_concepts = inferred_concepts or []
        self.persona = persona or CandidatePersona()
        self.education = education or EducationInfo()
        self.experience = experience or ExperienceInfo()
        self.soft_skills = soft_skills or []
        self.achievements = achievements or []
        self.research_topics = research_topics or []
        self.publications = publications or []
        self.leadership_roles = leadership_roles or []
        self.raw_text_hash = raw_text_hash

    def get_entities_by_type(self, *types: str) -> list[TypedEntity]:
        """Get all entities of the given type(s)."""
        result: list[TypedEntity] = []
        for t in types:
            result.extend(self.entities.get(t, []))
        return result

    def get_all_entity_names(self) -> list[str]:
        """Get all entity names across all types."""
        names: list[str] = []
        for entity_list in self.entities.values():
            for e in entity_list:
                names.append(e.name.lower())
        return names

    def get_sections_by_type(self, *types: str) -> list[SectionInfo]:
        """Get sections matching any of the given types."""
        return [s for s in self.sections if s.type in types]

    def to_dict(self) -> dict[str, Any]:
        return {
            "sections": [s.to_dict() for s in self.sections],
            "entities": {
                t: [e.to_dict() for e in ent_list]
                for t, ent_list in self.entities.items()
            },
            "inferred_concepts": [c.to_dict() for c in self.inferred_concepts],
            "persona": self.persona.to_dict(),
            "education": self.education.to_dict(),
            "experience": self.experience.to_dict(),
            "soft_skills": self.soft_skills,
            "achievements": self.achievements,
            "research_topics": self.research_topics,
            "publications": self.publications,
            "leadership_roles": self.leadership_roles,
            "raw_text_hash": self.raw_text_hash,
        }

    @classmethod
    def from_dict(cls, d: dict) -> StructuredProfile:
        return cls(
            sections=[SectionInfo.from_dict(s) for s in d.get("sections", [])],
            entities={
                t: [TypedEntity.from_dict(e) for e in ent_list]
                for t, ent_list in d.get("entities", {}).items()
            },
            inferred_concepts=[
                InferredConcept.from_dict(c) for c in d.get("inferred_concepts", [])
            ],
            persona=CandidatePersona.from_dict(d.get("persona", {})),
            education=EducationInfo.from_dict(d.get("education", {})),
            experience=ExperienceInfo.from_dict(d.get("experience", {})),
            soft_skills=d.get("soft_skills", []),
            achievements=d.get("achievements", []),
            research_topics=d.get("research_topics", []),
            publications=d.get("publications", []),
            leadership_roles=d.get("leadership_roles", []),
            raw_text_hash=d.get("raw_text_hash"),
        )


class HiringIntent:
    """
    Structured understanding of a job description's hiring intent.

    Produced once per JD and used by the matching pipeline to determine
    must-have vs nice-to-have requirements, domain focus, and intent.
    """

    __slots__ = (
        "must_have_skills",
        "nice_to_have_skills",
        "education",
        "experience_years",
        "experience_type",
        "research_focus",
        "technical_domains",
        "business_domains",
        "seniority",
        "personality_traits",
        "role_summary",
    )

    def __init__(
        self,
        must_have_skills: list[str] | None = None,
        nice_to_have_skills: list[str] | None = None,
        education: EducationInfo | None = None,
        experience_years: int | None = None,
        experience_type: str | None = None,
        research_focus: bool = False,
        technical_domains: list[str] | None = None,
        business_domains: list[str] | None = None,
        seniority: str | None = None,
        personality_traits: list[str] | None = None,
        role_summary: str | None = None,
    ):
        self.must_have_skills = must_have_skills or []
        self.nice_to_have_skills = nice_to_have_skills or []
        self.education = education or EducationInfo()
        self.experience_years = experience_years
        self.experience_type = experience_type
        self.research_focus = research_focus
        self.technical_domains = technical_domains or []
        self.business_domains = business_domains or []
        self.seniority = seniority
        self.personality_traits = personality_traits or []
        self.role_summary = role_summary

    def to_dict(self) -> dict[str, Any]:
        return {
            "must_have_skills": self.must_have_skills,
            "nice_to_have_skills": self.nice_to_have_skills,
            "education": self.education.to_dict(),
            "experience_years": self.experience_years,
            "experience_type": self.experience_type,
            "research_focus": self.research_focus,
            "technical_domains": self.technical_domains,
            "business_domains": self.business_domains,
            "seniority": self.seniority,
            "personality_traits": self.personality_traits,
            "role_summary": self.role_summary,
        }

    @classmethod
    def from_dict(cls, d: dict) -> HiringIntent:
        return cls(
            must_have_skills=d.get("must_have_skills", []),
            nice_to_have_skills=d.get("nice_to_have_skills", []),
            education=EducationInfo.from_dict(d.get("education", {})),
            experience_years=d.get("experience_years"),
            experience_type=d.get("experience_type"),
            research_focus=d.get("research_focus", False),
            technical_domains=d.get("technical_domains", []),
            business_domains=d.get("business_domains", []),
            seniority=d.get("seniority"),
            personality_traits=d.get("personality_traits", []),
            role_summary=d.get("role_summary"),
        )
