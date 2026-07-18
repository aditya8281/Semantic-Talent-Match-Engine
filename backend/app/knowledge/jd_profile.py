"""
JD Interest Profile Builder — expands explicit JD requirements into implicit
expectations using the ontology and knowledge graph.

Given a job description, this module:
1. Extracts explicit requirements (skills, domains, experience)
2. Expands each into implied competencies via the knowledge graph
3. Builds a comprehensive HiringIntent with explicit + implicit expectations

Example:
  JD: "Looking for an ML engineer to build scalable AI systems with RAG"
  Explicit: ml_engineer, scalable, ai, rag
  Implicit: vector_search, embeddings, information_retrieval, distributed_systems,
            model_deployment, backend_api, data_pipeline

Usage:
    from app.knowledge.jd_profile import build_jd_profile
    intent = build_jd_profile(text)
    # → HiringIntent(must_have=[...], nice_to_have=[...],
    #                 implicit_skills=[...], domain_focus=[...])
"""

from __future__ import annotations

import logging
import re
from typing import Any

from app.analysis.intent import IntentClassifier, JDIntent
from app.analysis.knowledge_graph import infer_concepts, expand_entity
from app.understanding.schemas import HiringIntent, EducationInfo

logger = logging.getLogger(__name__)

# ── JD section detection patterns ─────────────────────────────────────────────
SECTION_PATTERNS: list[tuple[re.Pattern, str]] = [
    (re.compile(r"(?i)\b(requirements?|what you.?ll need|qualifications?|what we look for|minimum qualifications?|basic qualifications?)\b"), "requirements"),
    (re.compile(r"(?i)\b(preferred qualifications?|nice to have|bonus points?|what would make you stand out|plus)\b"), "nice_to_have"),
    (re.compile(r"(?i)\b(about the role|about this position|the opportunity|what you.?ll do|responsibilities?|key responsibilities?|what you.?ll be working on|day to day)\b"), "responsibilities"),
    (re.compile(r"(?i)\b(benefits?|what we offer|perks?|compensation)\b"), "benefits"),
    (re.compile(r"(?i)\b(about us|our company|who we are|our mission|about [\w\s]+)\b"), "company"),
]


# ── Implicit competency expansion rules ───────────────────────────────────────
# Maps JD topic → expanded expectations
# Each entry: {domain/skill: {expanded_skills, weight}}
# Weight: how strongly the implicit expectation should count

IMPLICIT_EXPANSIONS: dict[str, dict[str, Any]] = {
    # AI / ML
    "machine_learning": {
        "expands_to": ["deep_learning", "feature_engineering", "model_evaluation",
                       "data_preprocessing", "experiment_tracking"],
        "weight": 0.7,
    },
    "deep_learning": {
        "expands_to": ["neural_networks", "cnn", "transformer", "backpropagation",
                       "training_pipeline", "gpu_programming"],
        "weight": 0.7,
    },
    "llm": {
        "expands_to": ["prompt_engineering", "rag", "fine_tuning", "tokenization",
                       "context_window", "embeddings", "vector_database",
                       "model_quantization", "evaluation"],
        "weight": 0.8,
    },
    "rag": {
        "expands_to": ["vector_search", "embeddings", "information_retrieval",
                       "dense_retrieval", "chunking", "document_indexing",
                       "reranking", "hybrid_search"],
        "weight": 0.9,
    },
    "nlp": {
        "expands_to": ["text_classification", "ner", "sentiment_analysis",
                       "tokenization", "sequence_labeling", "language_model"],
        "weight": 0.6,
    },
    "computer_vision": {
        "expands_to": ["image_classification", "object_detection", "segmentation",
                       "image_processing", "cnn", "data_augmentation"],
        "weight": 0.6,
    },

    # Infrastructure
    "scalable": {
        "expands_to": ["distributed_systems", "load_balancing", "caching",
                       "horizontal_scaling", "microservices", "async_pipelines"],
        "weight": 0.7,
    },
    "distributed_systems": {
        "expands_to": ["consensus", "replication", "sharding", "event_driven",
                       "message_queue", "fault_tolerance"],
        "weight": 0.7,
    },
    "kubernetes": {
        "expands_to": ["containerization", "docker", "helm", "service_mesh",
                       "scaling", "resource_management", "ci_cd"],
        "weight": 0.7,
    },
    "cloud": {
        "expands_to": ["aws", "gcp", "azure", "infrastructure_as_code",
                       "serverless", "object_storage"],
        "weight": 0.5,
    },
    "mlops": {
        "expands_to": ["model_deployment", "model_serving", "experiment_tracking",
                       "pipeline_orchestration", "monitoring", "drift_detection",
                       "model_versioning"],
        "weight": 0.8,
    },

    # Data
    "data_pipeline": {
        "expands_to": ["etl", "data_warehouse", "streaming", "batch_processing",
                       "data_quality", "orchestration", "airflow"],
        "weight": 0.7,
    },
    "real_time": {
        "expands_to": ["stream_processing", "kafka", "flink", "low_latency",
                       "event_driven", "websocket"],
        "weight": 0.6,
    },
    "big_data": {
        "expands_to": ["spark", "hadoop", "distributed_computing", "data_engineering",
                       "partitioning", "parquet"],
        "weight": 0.6,
    },

    # Engineering
    "backend": {
        "expands_to": ["api_design", "rest_api", "grpc", "database", "caching",
                       "authentication", "authorization", "testing"],
        "weight": 0.6,
    },
    "frontend": {
        "expands_to": ["react", "typescript", "css", "responsive_design",
                       "accessibility", "state_management", "testing"],
        "weight": 0.5,
    },
    "security": {
        "expands_to": ["authentication", "authorization", "encryption", "owasp",
                       "penetration_testing", "secure_coding", "compliance"],
        "weight": 0.6,
    },

    # Product / Research
    "research": {
        "expands_to": ["experimentation", "evaluation", "literature_review",
                       "sota", "publication", "hypothesis_testing"],
        "weight": 0.7,
    },
    "recommendation_system": {
        "expands_to": ["collaborative_filtering", "content_based_filtering",
                       "embedding", "ranking", "retrieval", "personalization",
                       "a_b_testing", "evaluation_metrics"],
        "weight": 0.8,
    },
    "search": {
        "expands_to": ["information_retrieval", "indexing", "ranking",
                       "query_understanding", "semantic_search", "bm25",
                       "vector_search", "relevance"],
        "weight": 0.7,
    },
}

# Additional phrase → implicit expectations (multi-word patterns)
PHRASE_EXPANSIONS: list[tuple[re.Pattern, list[str], float]] = [
    (re.compile(r"(?i)scalable\s+(ai|ml|system|platform|infrastructure)"),
     ["distributed_systems", "high_availability", "load_testing", "performance_optimization"], 0.8),
    (re.compile(r"(?i)(large[- ]scale|high[- ]traffic|millions?\s+of)"),
     ["distributed_systems", "caching", "horizontal_scaling", "performance"], 0.7),
    (re.compile(r"(?i)production[- ]?grade|production[- ]?ready|production[- ]?quality"),
     ["testing", "monitoring", "ci_cd", "deployment", "reliability"], 0.8),
    (re.compile(r"(?i)end[- ]to[- ]end|full[- ]?stack"),
     ["frontend", "backend", "database", "deployment", "testing"], 0.5),
    (re.compile(r"(?i)(state[- ]of[- ]the[- ]art|cutting[- ]edge|novel)"),
     ["research", "experimentation", "publication"], 0.6),
    (re.compile(r"(?i)cross[- ]functional|collaborat|team[- ]?lead"),
     ["leadership", "communication", "code_review", "mentoring"], 0.4),
    (re.compile(r"(?i)agile|scrum|kanban"),
     ["agile", "iterative_development", "sprint_planning"], 0.4),
    (re.compile(r"(?i)(highly[- ]?performant|low[- ]?latency|real[- ]?time)"),
     ["performance_optimization", "profiling", "caching", "async"], 0.7),
    (re.compile(r"(?i)(ai[\s-]?powered|intelligent[\s-]?|smart[\s-]?)"),
     ["machine_learning", "deep_learning", "nlp", "recommendation"], 0.6),
]


def _expand_jd_skills(
    jd_text: str,
    explicit_skills: list[str],
) -> tuple[list[dict[str, Any]], list[dict[str, Any]]]:
    """
    Expand explicit JD skills into implicit expectations.

    Returns:
        (expanded_competencies, uncovered_implicit)
        where each entry: {skill: str, weight: float, source: str}
    """
    lower = jd_text.lower()
    expanded: dict[str, dict[str, Any]] = {}
    uncovered: list[dict[str, Any]] = []

    # 1. Expand explicit skills via IMPLICIT_EXPANSIONS
    for skill in explicit_skills:
        skill_norm = skill.lower().replace(" ", "_").replace("-", "_")
        if skill_norm in IMPLICIT_EXPANSIONS:
            expansion = IMPLICIT_EXPANSIONS[skill_norm]
            for impl_skill in expansion["expands_to"]:
                if impl_skill not in expanded:
                    expanded[impl_skill] = {
                        "skill": impl_skill,
                        "weight": expansion["weight"],
                        "source": f"expanded_from:{skill}",
                    }

    # 2. Expand from entire JD text (phrase-level)
    for pattern, impl_skills, weight in PHRASE_EXPANSIONS:
        if pattern.search(lower):
            for impl_skill in impl_skills:
                if impl_skill not in expanded:
                    expanded[impl_skill] = {
                        "skill": impl_skill,
                        "weight": weight,
                        "source": f"phrase_match:{pattern.pattern[:40]}",
                    }

    # 3. KG entity expansion
    try:
        kg_entities = expand_entity(jd_text)
        if kg_entities:
            kg_inferred = infer_concepts(kg_entities, max_depth=1, min_confidence=0.4)
            for ic in kg_inferred:
                name = getattr(ic, "name", ic) if not isinstance(ic, str) else ic
                if isinstance(ic, dict):
                    name = ic.get("name", "")
                if not isinstance(name, str):
                    continue
                if name not in expanded:
                    expanded[name] = {
                        "skill": name,
                        "weight": getattr(ic, "confidence", 0.5) if hasattr(ic, "confidence") else 0.5,
                        "source": f"kg_inferred:{name}",
                    }
    except Exception as exc:
        logger.debug("KG expansion failed for JD: %s", exc)

    # 4. Identify uncovered implicit skills (not in explicit_skills)
    explicit_set = set(s.lower().replace(" ", "_").replace("-", "_") for s in explicit_skills)
    for skill_name, data in list(expanded.items()):
        if skill_name in explicit_set:
            # This was already explicitly mentioned — it's not "implicit"
            del expanded[skill_name]

    expanded_list = sorted(
        expanded.values(),
        key=lambda x: -x["weight"],
    )

    # Top 5 uncovered = highest-weight implied skills that aren't in explicit
    uncovered = expanded_list[:8]

    return expanded_list, uncovered


def classify_seniority(jd_text: str) -> str | None:
    """Detect seniority level from JD text."""
    lower = jd_text.lower()
    patterns: list[tuple[str, str]] = [
        (r"\bprincipal\b|\bstaff\b|\bfellow\b|\bdistinguished\b|\bhead of\b|\bdirector\b", "principal"),
        (r"\bsenior\b|\bsr\.?\b|\blead\b|\btech lead\b", "senior"),
        (r"\bmid[\s-]?level\b|\bintermediate\b", "mid"),
        (r"\bjunior\b|\bjr\.?\b|\bentry[\s-]?level\b|\bassociate\b|\bnew grad\b|\bgraduate\b", "entry"),
    ]
    for pattern, level in patterns:
        if re.search(pattern, lower):
            return level
    return None


def classify_experience_type(jd_text: str) -> str | None:
    """Detect the type of experience valued."""
    lower = jd_text.lower()
    if re.search(r"\bresearch\b|\bpublication\b|\bsota\b", lower):
        return "research"
    if re.search(r"\bstartup\b|\bfast[- ]?paced\b", lower):
        return "startup"
    if re.search(r"\bacademic\b|\bphd\b|\bthesis\b", lower):
        return "academic"
    if re.search(r"\bindustry\b|\bproduction\b|\benterprise\b", lower):
        return "industry"
    return None


def extract_years_requirement(jd_text: str) -> int | None:
    """Extract years of experience requirement from JD."""
    patterns = [
        r"(\d+)\s*\+\s*years?\s+of\s+(experience|hands.on|professional)",
        r"(\d+)\s*[-–to]+\s*(\d+)\s*years?\s+of\s+experience",
        r"at\s+least\s+(\d+)\s*years?\s+of",
        r"minimum\s+of\s+(\d+)\s*years?",
        r"(\d+)\s*\+\s*years?\s+experience",
    ]
    for pat in patterns:
        m = re.search(pat, jd_text, re.IGNORECASE)
        if m:
            groups = m.groups()
            vals = [int(g) for g in groups if g and g.isdigit()]
            if vals:
                return max(vals)
    return None


def build_jd_profile(
    jd_text: str,
    intent_classifier: IntentClassifier | None = None,
) -> dict[str, Any]:
    """
    Build a comprehensive JD profile with explicit + implicit expectations.

    Combines:
    - IntentClassifier output (intent, role type, depth)
    - Explicit skills from the JD text
    - Implicit expectations expanded via ontology/KG
    - Seniority, experience type, experience years

    Returns a dict compatible with the existing HiringIntent.to_dict() plus
    additional fields for implicit expectations.
    """
    # 1. Run intent classifier
    if intent_classifier is None:
        intent_classifier = IntentClassifier()
    jd_intent = intent_classifier.classify(jd_text)

    # 2. Extract explicit skills from JD via KG entity expansion
    explicit_entities = expand_entity(jd_text)

    # 3. Build explicit skill list (deduplicated)
    explicit_skills = list(set(explicit_entities))

    # 4. Detect must_have vs nice_to_have sections
    lower = jd_text.lower()
    must_have_section = ""
    nice_to_have_section = ""

    sections_found: list[tuple[str, str, int]] = []  # (type, content, pos)
    for pattern, stype in SECTION_PATTERNS:
        for m in pattern.finditer(jd_text):
            start = m.end()
            # Find the next section or end of text
            next_section_start = len(jd_text)
            for p2, _ in SECTION_PATTERNS:
                for m2 in p2.finditer(jd_text):
                    if m2.start() > start and m2.start() < next_section_start:
                        next_section_start = m2.start()
            content = jd_text[start:next_section_start].strip()
            sections_found.append((stype, content, start))

    sections_found.sort(key=lambda x: x[2])
    for stype, content, _ in sections_found:
        if stype in ("requirements", "responsibilities"):
            must_have_section += content + "\n"
        elif stype == "nice_to_have":
            nice_to_have_section += content + "\n"

    # If no structured sections found, use the full text
    if not must_have_section:
        must_have_section = jd_text

    # 5. Expand explicit skills into implicit expectations
    _, uncovered_implicit = _expand_jd_skills(jd_text, explicit_skills)

    # 6. Classify seniority, experience type, years
    seniority = classify_seniority(jd_text)
    exp_type = classify_experience_type(jd_text)
    exp_years = extract_years_requirement(jd_text)

    # 7. Build must-have and nice-to-have lists
    #    must_have = explicit skills in the requirements section
    must_have_text = must_have_section.lower()
    must_have: list[str] = []
    nice_to_have: list[str] = []
    for skill in explicit_skills:
        if skill.lower() in must_have_text:
            must_have.append(skill)
        else:
            nice_to_have.append(skill)

    # Also add nice-to-haves from explicit nice-to-have section
    if nice_to_have_section:
        n2h_text = nice_to_have_section.lower()
        for skill in explicit_skills:
            if skill.lower() in n2h_text and skill not in nice_to_have:
                nice_to_have.append(skill)

    # 8. Determine technical domains
    domains = set()
    # From KG expansion
    for ent in explicit_entities:
        from app.analysis.knowledge_graph import get_node
        node = get_node(ent)
        if node and node.get("type") in ("domain", "concept"):
            domains.add(ent)
    # From intent classifier
    if jd_intent.role_type:
        domains.add(jd_intent.role_type.replace("_", " "))

    # 9. Build standard HiringIntent
    hiring_intent = HiringIntent(
        must_have_skills=list(set(must_have)),
        nice_to_have_skills=list(set(nice_to_have)),
        education=EducationInfo(),
        experience_years=exp_years,
        experience_type=exp_type,
        research_focus=exp_type == "research",
        technical_domains=list(domains),
        seniority=seniority or jd_intent.required_depth or "mid",
    )

    # 10. Build enriched response with implicit expectations
    result = {
        **hiring_intent.to_dict(),
        # Extra JD profile fields
        "implicit_expectations": uncovered_implicit,
        "jd_intent": jd_intent.to_dict(),
        "detected_entities": explicit_skills,
        "role_type": jd_intent.role_type,
        "primary_intent": jd_intent.primary_intent,
        "secondary_intents": jd_intent.secondary_intents,
        "seniority": seniority,
        "confidence": jd_intent.confidence,
    }

    return result
