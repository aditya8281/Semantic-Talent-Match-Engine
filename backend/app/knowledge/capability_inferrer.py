"""
Capability Inference Engine — evidence-weighted capability detection.

Takes typed entities with source context from the AIExtractor/StructuredProfile
and infers higher-level capabilities. Unlike the KG's infer_concepts() which
uses raw entity-name overlap, this module receives source-type metadata
(skills-list mention vs project implementation vs research publication)
and weights evidence accordingly.

Source weights:
  project/implementation mention  → 1.0  (strongest signal)
  experience/role mention         → 0.9
  research/publication mention    → 0.9
  open_source/hackathon mention   → 0.8
  education mention               → 0.5
  skills-list mention             → 0.3  (weakest — claimed but unverified)
  summary mention                 → 0.2

Capabilities defined here represent what a candidate CAN DO, not just
which keywords appear. Examples: "Large Language Models", "Information
Retrieval", "Backend Engineering", "MLOps", "Computer Vision Research".
"""

from __future__ import annotations

import logging
from typing import Any

logger = logging.getLogger(__name__)

# ── Source weights ─────────────────────────────────────────────────────────
# How much confidence an entity mention carries based on where it appears.
SOURCE_WEIGHTS: dict[str, float] = {
    "project": 1.0,
    "experience": 0.9,
    "research": 0.9,
    "publications": 0.9,
    "open_source": 0.8,
    "hackathons": 0.8,
    "leadership": 0.8,
    "certifications": 0.7,
    "achievements": 0.7,
    "education": 0.5,
    "skills": 0.3,
    "summary": 0.2,
    "other": 0.3,
}

# ── Capability definitions ─────────────────────────────────────────────────
# Each capability: what entities + domains contribute evidence toward it.
# A capability is satisfied when accumulated evidence crosses the threshold.
# Threshold: 0.5 = moderate confidence, 0.7 = strong, 0.9 = very strong.

CAPABILITY_DEFS: dict[str, dict[str, Any]] = {
    "large_language_models": {
        "label": "Large Language Models",
        "domains": ["llm", "nlp"],
        "entities": [
            "gpt", "llama", "mistral", "gemma", "transformer", "attention",
            "rag", "prompt_engineering", "fine_tuning", "langchain",
            "llamaindex", "vector_database", "embeddings", "pretrained_model",
        ],
        "threshold": 0.5,
    },
    "information_retrieval": {
        "label": "Information Retrieval & Search",
        "domains": ["information_retrieval"],
        "entities": [
            "bm25", "tf_idf", "faiss", "elasticsearch", "vector_search",
            "dense_retrieval", "sparse_retrieval", "hybrid_search",
            "cross_encoder", "reranking", "qdrant", "weaviate", "pinecone",
            "semantic_search", "index",
        ],
        "threshold": 0.5,
    },
    "computer_vision": {
        "label": "Computer Vision",
        "domains": ["computer_vision"],
        "entities": [
            "cnn", "yolo", "resnet", "opencv", "image_classification",
            "object_detection", "segmentation", "vision_transformer",
            "image_processing", "face_recognition", "ocr",
        ],
        "threshold": 0.5,
    },
    "backend_engineering": {
        "label": "Backend Engineering",
        "domains": ["backend", "software_engineering"],
        "entities": [
            "fastapi", "django", "flask", "express", "spring", "grpc",
            "graphql", "rest_api", "postgresql", "redis", "kafka",
            "microservices", "distributed_systems", "api",
        ],
        "threshold": 0.4,
    },
    "mlops_infra": {
        "label": "MLOps & Infrastructure",
        "domains": ["mlops", "devops"],
        "entities": [
            "docker", "kubernetes", "terraform", "mlflow", "kubeflow",
            "ci_cd", "model_deployment", "model_serving", "monitoring",
            "airflow", "ray", "experiment_tracking",
        ],
        "threshold": 0.5,
    },
    "data_engineering": {
        "label": "Data Engineering",
        "domains": ["data_engineering"],
        "entities": [
            "spark", "kafka", "airflow", "etl", "data_pipeline",
            "flink", "hadoop", "snowflake", "bigquery", "dbt",
            "databricks", "pyspark",
        ],
        "threshold": 0.5,
    },
    "full_stack_development": {
        "label": "Full Stack Development",
        "domains": ["frontend", "backend", "web_development"],
        "entities": [
            "react", "nextjs", "typescript", "javascript", "nodejs",
            "tailwind", "css", "html", "fastapi", "django", "graphql",
            "postgresql", "redis",
        ],
        "threshold": 0.5,
    },
    "research_engineering": {
        "label": "Research & Applied Science",
        "domains": [],
        "entities": [
            "research", "experiment", "publication", "paper", "sota",
            "novel", "prototype", "hypothesis", "evaluation",
            "benchmark", "ablation",
        ],
        "threshold": 0.4,
    },
    "cloud_engineering": {
        "label": "Cloud Engineering",
        "domains": [],
        "entities": [
            "aws", "gcp", "azure", "lambda", "s3", "ec2", "cloud_run",
            "gke", "eks", "terraform", "cloudformation",
        ],
        "threshold": 0.4,
    },
    "systems_programming": {
        "label": "Systems Programming",
        "domains": [],
        "entities": [
            "rust", "c++", "cpp", "c", "go", "embedded", "compiler",
            "performance_critical", "low_latency", "kernel",
        ],
        "threshold": 0.4,
    },
    "generative_ai": {
        "label": "Generative AI",
        "domains": ["generative_ai"],
        "entities": [
            "diffusion", "gan", "gpt", "stable_diffusion", "dall-e",
            "text_to_image", "image_generation", "code_generation",
            "synthetic_data", "generative_model",
        ],
        "threshold": 0.5,
    },
}


def _normalize(name: str) -> str:
    """Normalize entity/concept name for lookup."""
    return name.lower().replace("-", "_").replace(" ", "_")


def infer_capabilities(
    entity_names: list[str],
    entity_source_map: dict[str, list[str]] | None = None,
    kg_inferred_concepts: list[Any] | None = None,
    section_types: list[str] | None = None,
    min_confidence: float = 0.3,
) -> list[dict[str, Any]]:
    """
    Infer high-level capabilities from extracted entities and source context.

    Args:
        entity_names: All entity names extracted from the resume.
        entity_source_map: Optional {entity_name: [section_types_where_found]}.
                           When provided, weights evidence by source type.
        kg_inferred_concepts: Concepts inferred by knowledge_graph.infer_concepts().
                              These contribute as additional evidence.
        section_types: The section types present in the resume (for context).
        min_confidence: Minimum confidence to include a capability.

    Returns:
        [{"capability": str, "label": str, "confidence": float, "evidence": [str]}, ...]
        sorted by confidence descending.
    """
    entity_set = set(_normalize(e) for e in entity_names)
    section_set = set(s or "other" for s in (section_types or []))

    # Build entity → source weight lookup
    source_weight_map: dict[str, float] = {}
    if entity_source_map:
        for ent, sources in entity_source_map.items():
            weight = 0.0
            for src in sources:
                w = SOURCE_WEIGHTS.get(src, 0.3)
                if w > weight:
                    weight = w
            source_weight_map[_normalize(ent)] = weight

    # Build KG-inferred concept map for cross-referencing
    kg_concept_set: set[str] = set()
    if kg_inferred_concepts:
        for c in kg_inferred_concepts:
            name = getattr(c, "name", c) if not isinstance(c, str) else c
            kg_concept_set.add(_normalize(name))

    # Evaluate each capability
    results: list[dict[str, Any]] = []

    for cap_key, cap_def in CAPABILITY_DEFS.items():
        evidence: list[str] = []
        total_weight = 0.0

        # 1. Direct entity hits (with source weighting when available)
        for ent in cap_def.get("entities", []):
            if ent in entity_set:
                src_w = source_weight_map.get(ent, 0.5)
                total_weight += src_w
                evidence.append(f"Entity match: {ent}")

        # 2. Domain hits (from ontology parent concepts)
        for domain in cap_def.get("domains", []):
            d_norm = _normalize(domain)
            if d_norm in entity_set:
                total_weight += 0.7
                evidence.append(f"Domain match: {domain}")
            elif d_norm in kg_concept_set:
                total_weight += 0.5
                evidence.append(f"Inferred domain: {domain}")

        # 3. KG-inferred concept reinforcement
        for concept in kg_concept_set:
            c_norm = _normalize(concept)
            if c_norm == cap_key or c_norm in cap_def.get("domains", []):
                total_weight += 0.4
                if f"Inferred domain: {c_norm}" not in evidence:
                    evidence.append(f"Concept reinforcement: {c_norm}")
                    break

        # 4. Section type bonus (research sections boost research capability)
        if cap_key == "research_engineering":
            for st in section_set:
                if st in ("research", "publications", "achievements"):
                    total_weight += 0.3
                    evidence.append(f"Research section present: {st}")
                    break

        # Normalize confidence to [0, 1]
        confidence = min(total_weight / 2.0, 1.0)  # 2.0 = max reasonable evidence

        # Boost if multiple independent entity categories contribute
        entity_sources_used = set()
        if entity_source_map:
            for ent in cap_def.get("entities", []):
                if ent in entity_set and ent in source_weight_map:
                    entity_sources_used.update(entity_source_map.get(ent, []))
        diversity_bonus = min(len(entity_sources_used) * 0.05, 0.2)
        confidence = min(confidence + diversity_bonus, 1.0)

        if confidence >= min_confidence and evidence:
            # Deduplicate evidence list
            seen: set[str] = set()
            deduped_ev: list[str] = []
            for ev in evidence:
                if ev not in seen:
                    seen.add(ev)
                    deduped_ev.append(ev)

            results.append({
                "capability": cap_key,
                "label": cap_def["label"],
                "confidence": round(confidence, 3),
                "evidence": deduped_ev[:6],
            })

    # Sort by confidence descending
    results.sort(key=lambda r: -r["confidence"])
    return results


def build_source_map(profile: Any) -> dict[str, list[str]]:
    """
    Build entity → [section_types] map from a StructuredProfile.

    Maps each entity name to the section types where it was found,
    enabling source-weighted capability inference.

    Args:
        profile: StructuredProfile instance with sections and entities.

    Returns:
        {entity_name: ["project", "skills", "experience", ...]}
    """
    source_map: dict[str, list[str]] = {}

    # Iterate over sections and find entity mentions
    if not hasattr(profile, "sections") or not hasattr(profile, "entities"):
        return source_map

    # Pre-build set of all entity names for fast lookup
    all_entity_names: set[str] = set()
    for ent_list in profile.entities.values():
        for e in ent_list:
            all_entity_names.add(e.name.lower())

    for section in profile.sections:
        section_type = section.type or "other"
        content_lower = section.content.lower()

        for ent_name in all_entity_names:
            if ent_name in content_lower:
                source_map.setdefault(ent_name, [])
                if section_type not in source_map[ent_name]:
                    source_map[ent_name].append(section_type)

    return source_map
