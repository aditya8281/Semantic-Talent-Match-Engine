"""
Knowledge Graph v2: typed entities with rich relationships + inference engine.

Replaces the flat ontology tree with a graph where every node has a type
and edges carry relationship semantics (is_a, used_for, part_of, requires, ...).

The inference engine walks the graph to derive concepts from specific entities:
  resume has BM25 + FAISS + Cross Encoder
    → walks KG: each is_a retrieval_algorithm / ranking_model
    → parent: information_retrieval
    → InferredConcept("Information Retrieval", confidence=0.95)

Usage:
    from app.analysis.knowledge_graph import kg, infer_concepts, get_coverage_v2

    concepts = infer_concepts(["bm25", "faiss", "cross_encoder"])
    # → [InferredConcept("information retrieval", 0.97, ["bm25","faiss","cross_encoder"])]

    score = get_coverage_v2(jd_concepts=["machine learning", "python"],
                            resume_skills=["python", "pytorch", "cnn"])
    # → 0.85  (exact for python, inferred for ML via pytorch+cnn)
"""

from __future__ import annotations

import logging
from typing import Any

logger = logging.getLogger(__name__)


# ═══════════════════════════════════════════════════════════════════════════
# Entity types
# ═══════════════════════════════════════════════════════════════════════════

LANGUAGE = "language"
FRAMEWORK = "framework"
LIBRARY = "library"
TOOL = "tool"
TECHNIQUE = "technique"
DOMAIN = "domain"
CONCEPT = "concept"
PLATFORM = "platform"
DATABASE = "database"
CLOUD = "cloud"
PARADIGM = "paradigm"
PROTOCOL = "protocol"
STANDARD = "standard"
HARDWARE = "hardware"
OS = "os"
OTHER = "other"

# ═══════════════════════════════════════════════════════════════════════════
# Relationship types
# ═══════════════════════════════════════════════════════════════════════════

IS_A = "is_a"
PART_OF = "part_of"
USED_FOR = "used_for"
USED_IN = "used_in"
REQUIRES = "requires"
RELATED_TO = "related_to"
VARIANT_OF = "variant_of"
CONTAINS = "contains"
EXTENDS = "extends"
USES = "uses"

# ═══════════════════════════════════════════════════════════════════════════
# Weight for each relationship type in inference scoring
# ═══════════════════════════════════════════════════════════════════════════

REL_WEIGHTS: dict[str, float] = {
    IS_A: 1.0,          # direct parent → full signal
    PART_OF: 0.9,       # component of → strong signal
    USED_FOR: 0.7,      # application → good signal
    USED_IN: 0.7,       # domain membership → good signal
    REQUIRES: 0.5,      # dependency → moderate signal
    RELATED_TO: 0.3,    # peer → weak signal
    VARIANT_OF: 0.6,    # variant → decent signal
    CONTAINS: 0.8,      # contains → strong inverse
    EXTENDS: 0.6,       # extends → decent signal
    USES: 0.7,          # uses → good signal
}

# ═══════════════════════════════════════════════════════════════════════════
# The Knowledge Graph
# ═══════════════════════════════════════════════════════════════════════════

# Each node: {name: {type, relationships: {rel_type: [target_names]}}}
_RAW_KG: dict[str, dict[str, Any]] = {
    # ── Programming Languages ──────────────────────────────────────────
    "python": {
        "type": LANGUAGE,
        "relationships": {
            IS_A: ["programming_language"],
            USED_FOR: [
                "machine_learning", "deep_learning", "data_science",
                "web_development", "backend", "automation", "scripting",
                "devops", "scientific_computing", "nlp", "computer_vision",
            ],
        },
    },
    "javascript": {"type": LANGUAGE, "relationships": {IS_A: ["programming_language"], USED_FOR: ["web_development", "frontend", "backend"]}},
    "typescript": {"type": LANGUAGE, "relationships": {IS_A: ["programming_language"], USED_FOR: ["web_development", "frontend", "backend"], EXTENDS: ["javascript"]}},
    "java": {"type": LANGUAGE, "relationships": {IS_A: ["programming_language"], USED_FOR: ["backend", "android", "enterprise"]}},
    "cpp": {"type": LANGUAGE, "relationships": {IS_A: ["programming_language"], USED_FOR: ["systems_programming", "game_development", "computer_vision", "embedded"]}},
    "c++": {"type": LANGUAGE, "relationships": {IS_A: ["programming_language"], USED_FOR: ["systems_programming", "game_development", "computer_vision"]}},
    "c": {"type": LANGUAGE, "relationships": {IS_A: ["programming_language"], USED_FOR: ["systems_programming", "embedded"]}},
    "go": {"type": LANGUAGE, "relationships": {IS_A: ["programming_language"], USED_FOR: ["backend", "cloud", "devops"]}},
    "rust": {"type": LANGUAGE, "relationships": {IS_A: ["programming_language"], USED_FOR: ["systems_programming", "backend", "performance_critical"]}},
    "r": {"type": LANGUAGE, "relationships": {IS_A: ["programming_language"], USED_FOR: ["data_science", "statistics", "bioinformatics"]}},
    "sql": {"type": LANGUAGE, "relationships": {IS_A: ["query_language"], USED_FOR: ["data_analysis", "database", "backend"]}},
    "scala": {"type": LANGUAGE, "relationships": {IS_A: ["programming_language"], USED_FOR: ["big_data", "backend", "data_engineering"]}},
    "kotlin": {"type": LANGUAGE, "relationships": {IS_A: ["programming_language"], USED_FOR: ["android", "backend"]}},
    "swift": {"type": LANGUAGE, "relationships": {IS_A: ["programming_language"], USED_FOR: ["ios", "macos"]}},
    "ruby": {"type": LANGUAGE, "relationships": {IS_A: ["programming_language"], USED_FOR: ["web_development", "backend"]}},
    "php": {"type": LANGUAGE, "relationships": {IS_A: ["programming_language"], USED_FOR: ["web_development", "backend"]}},
    "matlab": {"type": LANGUAGE, "relationships": {IS_A: ["programming_language"], USED_FOR: ["scientific_computing", "computer_vision", "research"]}},
    "bash": {"type": LANGUAGE, "relationships": {IS_A: ["scripting_language"], USED_FOR: ["devops", "automation"]}},

    # ── ML/DL Frameworks ───────────────────────────────────────────────
    "pytorch": {
        "type": FRAMEWORK,
        "relationships": {
            IS_A: ["deep_learning_framework", "ml_framework"],
            USED_FOR: ["deep_learning", "research", "neural_networks", "computer_vision", "nlp"],
            REQUIRES: ["python"],
            RELATED_TO: ["tensorflow", "jax", "onnx"],
        },
    },
    "tensorflow": {
        "type": FRAMEWORK,
        "relationships": {
            IS_A: ["deep_learning_framework", "ml_framework"],
            USED_FOR: ["deep_learning", "production_ml", "neural_networks"],
            REQUIRES: ["python"],
            RELATED_TO: ["pytorch", "keras", "jax"],
        },
    },
    "keras": {"type": FRAMEWORK, "relationships": {IS_A: ["deep_learning_framework"], USED_FOR: ["deep_learning"], REQUIRES: ["python"]}},
    "jax": {"type": FRAMEWORK, "relationships": {IS_A: ["deep_learning_framework"], USED_FOR: ["research", "deep_learning"], REQUIRES: ["python"]}},
    "onnx": {"type": FRAMEWORK, "relationships": {IS_A: ["ml_framework"], USED_FOR: ["model_deployment", "interoperability"]}},

    # ── ML Libraries ───────────────────────────────────────────────────
    "scikit-learn": {"type": LIBRARY, "relationships": {IS_A: ["ml_library"], USED_FOR: ["machine_learning", "data_science"], REQUIRES: ["python"]}},
    "sklearn": {"type": LIBRARY, "relationships": {IS_A: ["ml_library"], USED_FOR: ["machine_learning", "data_science"], REQUIRES: ["python"]}},
    "numpy": {"type": LIBRARY, "relationships": {IS_A: ["numerical_library"], USED_FOR: ["data_science", "scientific_computing", "machine_learning"], REQUIRES: ["python"]}},
    "pandas": {"type": LIBRARY, "relationships": {IS_A: ["data_library"], USED_FOR: ["data_analysis", "data_science"], REQUIRES: ["python"]}},
    "transformers": {"type": LIBRARY, "relationships": {IS_A: ["nlp_library"], USED_FOR: ["nlp", "deep_learning"], REQUIRES: ["python", "pytorch"]}},
    "huggingface": {"type": LIBRARY, "relationships": {IS_A: ["nlp_library"], USED_FOR: ["nlp", "ml"], REQUIRES: ["python"]}},
    "opencv": {"type": LIBRARY, "relationships": {IS_A: ["computer_vision_library"], USED_FOR: ["computer_vision", "image_processing"], REQUIRES: ["python", "cpp"]}},
    "nltk": {"type": LIBRARY, "relationships": {IS_A: ["nlp_library"], USED_FOR: ["nlp", "text_processing"]}},
    "spacy": {"type": LIBRARY, "relationships": {IS_A: ["nlp_library"], USED_FOR: ["nlp", "text_processing"]}},
    "langchain": {"type": LIBRARY, "relationships": {IS_A: ["llm_framework"], USED_FOR: ["llm_applications", "rag", "agents"]}},
    "llamaindex": {"type": LIBRARY, "relationships": {IS_A: ["llm_framework"], USED_FOR: ["rag", "document_indexing", "llm_applications"]}},
    "xgboost": {"type": LIBRARY, "relationships": {IS_A: ["ml_library"], USED_FOR: ["machine_learning", "tabular_data"]}},
    "lightgbm": {"type": LIBRARY, "relationships": {IS_A: ["ml_library"], USED_FOR: ["machine_learning", "tabular_data"]}},

    # ── Deep Learning Techniques ────────────────────────────────────────
    "cnn": {"type": TECHNIQUE, "relationships": {IS_A: ["neural_network_architecture", "deep_learning_technique"], USED_IN: ["computer_vision", "image_recognition"]}},
    "rnn": {"type": TECHNIQUE, "relationships": {IS_A: ["neural_network_architecture", "deep_learning_technique"], USED_IN: ["nlp", "sequence_modeling"]}},
    "lstm": {"type": TECHNIQUE, "relationships": {IS_A: ["neural_network_architecture", "rnn_variant"], USED_IN: ["nlp", "time_series"]}},
    "transformer": {"type": TECHNIQUE, "relationships": {IS_A: ["neural_network_architecture", "deep_learning_technique"], USED_IN: ["nlp", "computer_vision", "audio"]}},
    "attention": {"type": TECHNIQUE, "relationships": {IS_A: ["deep_learning_technique"], USED_IN: ["nlp", "transformer", "computer_vision"]}},
    "vision_transformer": {"type": TECHNIQUE, "relationships": {IS_A: ["transformer_variant", "deep_learning_technique"], USED_IN: ["computer_vision"]}},
    "vit": {"type": TECHNIQUE, "relationships": {IS_A: ["transformer_variant", "deep_learning_technique"], USED_IN: ["computer_vision"]}},
    "diffusion": {"type": TECHNIQUE, "relationships": {IS_A: ["generative_model", "deep_learning_technique"], USED_IN: ["image_generation", "computer_vision"]}},
    "gan": {"type": TECHNIQUE, "relationships": {IS_A: ["generative_model", "deep_learning_technique"], USED_IN: ["image_generation", "computer_vision"]}},
    "reinforcement_learning": {"type": TECHNIQUE, "relationships": {IS_A: ["ml_technique"], USED_IN: ["robotics", "gaming", "control_systems"]}},
    "transfer_learning": {"type": TECHNIQUE, "relationships": {IS_A: ["ml_technique"], USED_FOR: ["efficient_training", "domain_adaptation"]}},
    "fine_tuning": {"type": TECHNIQUE, "relationships": {IS_A: ["ml_technique"], USED_FOR: ["model_adaptation", "transfer_learning"]}},
    "quantization": {"type": TECHNIQUE, "relationships": {IS_A: ["ml_technique"], USED_FOR: ["model_optimization", "deployment"]}},
    "distillation": {"type": TECHNIQUE, "relationships": {IS_A: ["ml_technique"], USED_FOR: ["model_compression", "efficiency"]}},

    # ── NN Architectures ────────────────────────────────────────────────
    "resnet": {"type": TECHNIQUE, "relationships": {IS_A: ["cnn_architecture"], USED_IN: ["computer_vision"], RELATED_TO: ["cnn"]}},
    "yolo": {"type": TECHNIQUE, "relationships": {IS_A: ["object_detection_architecture"], USED_IN: ["computer_vision"]}},
    "bert": {"type": TECHNIQUE, "relationships": {IS_A: ["transformer_architecture", "language_model"], USED_IN: ["nlp"]}},
    "gpt": {"type": TECHNIQUE, "relationships": {IS_A: ["transformer_architecture", "language_model"], USED_IN: ["nlp", "generation"]}},
    "t5": {"type": TECHNIQUE, "relationships": {IS_A: ["transformer_architecture", "language_model"], USED_IN: ["nlp"]}},
    "clip": {"type": TECHNIQUE, "relationships": {IS_A: ["multimodal_model"], USED_IN: ["vision_language", "computer_vision", "nlp"]}},

    # ── AI/ML Domains ──────────────────────────────────────────────────
    "machine_learning": {"type": DOMAIN, "relationships": {IS_A: ["ai_domain"], CONTAINS: ["deep_learning", "supervised_learning", "unsupervised_learning", "reinforcement_learning"], USED_IN: ["data_science", "ai"]}},
    "deep_learning": {"type": DOMAIN, "relationships": {IS_A: ["ml_subdomain", "ai_domain"], CONTAINS: ["cnn", "rnn", "transformer", "gan", "diffusion", "neural_networks"]}},
    "computer_vision": {"type": DOMAIN, "relationships": {IS_A: ["ai_domain"], USES: ["cnn", "transformer", "resnet", "yolo", "opencv"], CONTAINS: ["image_classification", "object_detection", "segmentation", "face_recognition"]}},
    "nlp": {"type": DOMAIN, "relationships": {IS_A: ["ai_domain"], USES: ["transformer", "bert", "gpt", "spacy", "nltk"], CONTAINS: ["text_classification", "ner", "sentiment", "translation", "summarization"]}},
    "data_science": {"type": DOMAIN, "relationships": {IS_A: ["ai_domain"], USES: ["python", "pandas", "numpy", "scikit-learn", "sql", "r"]}},
    "data_engineering": {"type": DOMAIN, "relationships": {IS_A: ["engineering_domain"], USES: ["python", "sql", "spark", "airflow", "kafka", "etl"]}},

    # ── Information Retrieval & Search ─────────────────────────────────
    "information_retrieval": {"type": DOMAIN, "relationships": {IS_A: ["ai_domain"], CONTAINS: ["bm25", "tf_idf", "dense_retrieval", "sparse_retrieval", "hybrid_search", "vector_search", "ranking"], USES: ["faiss", "elasticsearch", "qdrant", "weaviate", "pinecone"]}},
    "bm25": {"type": TECHNIQUE, "relationships": {IS_A: ["retrieval_algorithm", "sparse_retrieval"], USED_IN: ["information_retrieval", "search"]}},
    "tf_idf": {"type": TECHNIQUE, "relationships": {IS_A: ["retrieval_algorithm", "sparse_retrieval"], USED_IN: ["information_retrieval", "search"]}},
    "dense_retrieval": {"type": TECHNIQUE, "relationships": {IS_A: ["retrieval_algorithm"], USED_IN: ["information_retrieval"], USES: ["embeddings", "faiss"]}},
    "sparse_retrieval": {"type": TECHNIQUE, "relationships": {IS_A: ["retrieval_algorithm"], USED_IN: ["information_retrieval"], CONTAINS: ["bm25", "tf_idf"]}},
    "hybrid_search": {"type": TECHNIQUE, "relationships": {IS_A: ["retrieval_algorithm"], USED_IN: ["information_retrieval"], REQUIRES: ["dense_retrieval", "sparse_retrieval"]}},
    "vector_search": {"type": TECHNIQUE, "relationships": {IS_A: ["retrieval_algorithm"], USED_IN: ["information_retrieval"], USES: ["faiss", "qdrant"]}},
    "faiss": {"type": LIBRARY, "relationships": {IS_A: ["vector_search_library"], USED_IN: ["information_retrieval", "dense_retrieval"], REQUIRES: ["python"]}},
    "elasticsearch": {"type": TOOL, "relationships": {IS_A: ["search_engine"], USED_IN: ["information_retrieval", "search"]}},
    "qdrant": {"type": DATABASE, "relationships": {IS_A: ["vector_database"], USED_IN: ["information_retrieval", "vector_search"]}},
    "weaviate": {"type": DATABASE, "relationships": {IS_A: ["vector_database"], USED_IN: ["information_retrieval"]}},
    "pinecone": {"type": DATABASE, "relationships": {IS_A: ["vector_database"], USED_IN: ["information_retrieval"]}},
    "cross_encoder": {"type": TECHNIQUE, "relationships": {IS_A: ["ranking_model", "re_ranking_technique"], USED_IN: ["information_retrieval", "ranking"]}},
    "re_ranking": {"type": TECHNIQUE, "relationships": {IS_A: ["retrieval_technique"], USED_IN: ["information_retrieval"], USES: ["cross_encoder"]}},

    # ── MLOps & Infrastructure ─────────────────────────────────────────
    "docker": {"type": TOOL, "relationships": {IS_A: ["containerization"], USED_FOR: ["devops", "deployment", "mlops"]}},
    "kubernetes": {"type": TOOL, "relationships": {IS_A: ["orchestration", "container_management"], USED_FOR: ["devops", "deployment", "mlops"]}},
    "mlops": {"type": DOMAIN, "relationships": {IS_A: ["engineering_domain"], USES: ["docker", "kubernetes", "mlflow", "kubeflow", "ci_cd"]}},
    "mlflow": {"type": TOOL, "relationships": {IS_A: ["mlops_tool"], USED_FOR: ["experiment_tracking", "model_registry"]}},
    "kubeflow": {"type": TOOL, "relationships": {IS_A: ["mlops_tool"], USED_FOR: ["ml_pipelines", "model_deployment"]}},
    "airflow": {"type": TOOL, "relationships": {IS_A: ["workflow_orchestrator"], USED_FOR: ["data_pipelines", "etl", "scheduling"]}},
    "kafka": {"type": TOOL, "relationships": {IS_A: ["message_queue", "stream_processing"], USED_FOR: ["data_pipelines", "real_time_processing"]}},
    "spark": {"type": TOOL, "relationships": {IS_A: ["distributed_computing_framework"], USED_FOR: ["big_data", "data_engineering", "ml"]}},

    # ── Web Frameworks (backend) ────────────────────────────────────────
    "fastapi": {"type": FRAMEWORK, "relationships": {IS_A: ["web_framework"], USED_FOR: ["backend", "api_development"], REQUIRES: ["python"]}},
    "django": {"type": FRAMEWORK, "relationships": {IS_A: ["web_framework"], USED_FOR: ["backend", "web_development"], REQUIRES: ["python"]}},
    "flask": {"type": FRAMEWORK, "relationships": {IS_A: ["web_framework"], USED_FOR: ["backend", "api_development"], REQUIRES: ["python"]}},
    "express": {"type": FRAMEWORK, "relationships": {IS_A: ["web_framework"], USED_FOR: ["backend", "api_development"], REQUIRES: ["javascript", "nodejs"]}},
    "nodejs": {"type": PLATFORM, "relationships": {IS_A: ["runtime"], USED_FOR: ["backend", "web_development"]}},
    "nextjs": {"type": FRAMEWORK, "relationships": {IS_A: ["web_framework", "react_framework"], USED_FOR: ["frontend", "web_development", "fullstack"], REQUIRES: ["javascript", "react"]}},
    "react": {"type": FRAMEWORK, "relationships": {IS_A: ["frontend_framework"], USED_FOR: ["frontend", "web_development"], REQUIRES: ["javascript"]}},
    "tailwind": {"type": FRAMEWORK, "relationships": {IS_A: ["css_framework"], USED_FOR: ["frontend", "styling"], REQUIRES: ["css"]}},

    # ── RAG / LLM App ──────────────────────────────────────────────────
    "rag": {"type": TECHNIQUE, "relationships": {IS_A: ["llm_application_pattern"], USES: ["information_retrieval", "vector_search", "llm", "embeddings"]}},
    "embeddings": {"type": CONCEPT, "relationships": {IS_A: ["representation_learning"], USED_IN: ["nlp", "information_retrieval", "dense_retrieval"]}},
    "prompt_engineering": {"type": TECHNIQUE, "relationships": {IS_A: ["llm_technique"], USED_FOR: ["llm_applications"]}},
    "vector_database": {"type": CONCEPT, "relationships": {IS_A: ["database_type"], USED_IN: ["information_retrieval", "rag"], CONTAINS: ["qdrant", "weaviate", "pinecone", "chroma", "milvus"]}},
    "chroma": {"type": DATABASE, "relationships": {IS_A: ["vector_database"], USED_IN: ["rag", "information_retrieval"]}},

    # ── Cloud & DevOps ─────────────────────────────────────────────────
    "aws": {"type": CLOUD, "relationships": {IS_A: ["cloud_platform"], CONTAINS: ["lambda", "s3", "ec2", "sagemaker", "bedrock"], USED_FOR: ["cloud_computing", "deployment"]}},
    "gcp": {"type": CLOUD, "relationships": {IS_A: ["cloud_platform"], USED_FOR: ["cloud_computing"]}},
    "azure": {"type": CLOUD, "relationships": {IS_A: ["cloud_platform"], USED_FOR: ["cloud_computing"]}},
    "lambda": {"type": PLATFORM, "relationships": {IS_A: ["serverless_compute"], PART_OF: ["aws"]}},
    "s3": {"type": PLATFORM, "relationships": {IS_A: ["object_storage"], PART_OF: ["aws"]}},
    "ec2": {"type": PLATFORM, "relationships": {IS_A: ["compute"], PART_OF: ["aws"]}},
    "sagemaker": {"type": PLATFORM, "relationships": {IS_A: ["ml_platform"], PART_OF: ["aws"], USED_FOR: ["mlops", "model_training", "deployment"]}},
    "git": {"type": TOOL, "relationships": {IS_A: ["version_control"], USED_FOR: ["development", "collaboration"]}},
    "ci_cd": {"type": CONCEPT, "relationships": {IS_A: ["devops_practice"], USED_FOR: ["deployment", "automation"]}},

    # ── Databases ──────────────────────────────────────────────────────
    "postgresql": {"type": DATABASE, "relationships": {IS_A: ["relational_database"], USED_FOR: ["backend", "data_storage"]}},
    "mysql": {"type": DATABASE, "relationships": {IS_A: ["relational_database"], USED_FOR: ["backend", "data_storage"]}},
    "mongodb": {"type": DATABASE, "relationships": {IS_A: ["nosql_database"], USED_FOR: ["backend", "data_storage"]}},
    "redis": {"type": DATABASE, "relationships": {IS_A: ["cache", "key_value_store"], USED_FOR: ["caching", "backend"]}},
    "sqlite": {"type": DATABASE, "relationships": {IS_A: ["relational_database", "embedded_database"], USED_FOR: ["backend", "local_storage"]}},

    # ── Broad Concepts ─────────────────────────────────────────────────
    "ai": {"type": DOMAIN, "relationships": {IS_A: ["field"], CONTAINS: ["machine_learning", "deep_learning", "nlp", "computer_vision", "robotics"]}},
    "generative_ai": {"type": DOMAIN, "relationships": {IS_A: ["ai_domain"], USES: ["diffusion", "gan", "gpt", "transformer"]}},
    "backend": {"type": DOMAIN, "relationships": {IS_A: ["engineering_domain"], USES: ["python", "fastapi", "django", "sql", "redis", "postgresql"]}},
    "frontend": {"type": DOMAIN, "relationships": {IS_A: ["engineering_domain"], USES: ["javascript", "typescript", "react", "nextjs", "css", "html"]}},
    "fullstack": {"type": DOMAIN, "relationships": {IS_A: ["engineering_domain"], REQUIRES: ["frontend", "backend"]}},
    "devops": {"type": DOMAIN, "relationships": {IS_A: ["engineering_domain"], USES: ["docker", "kubernetes", "ci_cd", "aws", "bash"]}},
    "big_data": {"type": DOMAIN, "relationships": {IS_A: ["engineering_domain"], USES: ["spark", "kafka", "hadoop", "scala"]}},
    "research": {"type": CONCEPT, "relationships": {USED_IN: ["machine_learning", "deep_learning", "computer_vision", "nlp", "ai"]}},
}

# ═══════════════════════════════════════════════════════════════════════════
# Derived indices (built at import time)
# ═══════════════════════════════════════════════════════════════════════════

# Meta-concepts we don't traverse through for inference (too broad).
# Without this, faiss → requires python → used_for web_development → ...
_STOP_NODES: set[str] = {
    "programming_language",
    "scripting_language",
    "query_language",
    "runtime",
    "field",
}

# Reverse index: target_name → list of (source_name, rel_type)
_CHILD_INDEX: dict[str, list[tuple[str, str]]] = {}

# Forward index: source_name → list of (target_name, rel_type, weight)
_FWD_INDEX: dict[str, list[tuple[str, float, str]]] = {}

# Entity type index: entity_type → list of node names
_TYPE_INDEX: dict[str, list[str]] = {}


def _build_indices():
    global _NODES, _CHILD_INDEX, _FWD_INDEX, _TYPE_INDEX
    _NODES = {}
    _CHILD_INDEX = {}
    _FWD_INDEX = {}
    _TYPE_INDEX = {}

    for name, node in _RAW_KG.items():
        key = name.lower()
        _NODES[key] = node
        etype = node.get("type", OTHER)
        _TYPE_INDEX.setdefault(etype, []).append(key)

        fwd_entries: list[tuple[str, float, str]] = []
        for rel_type, targets in node.get("relationships", {}).items():
            weight = REL_WEIGHTS.get(rel_type, 0.5)
            for target in targets:
                tkey = target.lower()
                fwd_entries.append((tkey, weight, rel_type))
                _CHILD_INDEX.setdefault(tkey, []).append((key, rel_type))
        _FWD_INDEX[key] = fwd_entries

    logger.debug(
        "KG built: %d nodes, %d types",
        len(_NODES),
        len(_TYPE_INDEX),
    )


_build_indices()


# ═══════════════════════════════════════════════════════════════════════════
# Public API
# ═══════════════════════════════════════════════════════════════════════════


def get_node(name: str) -> dict | None:
    """Get KG node data for an entity name (case-insensitive)."""
    return _NODES.get(name.lower())


def get_type(name: str) -> str | None:
    """Get the entity type for a name."""
    node = get_node(name)
    return node["type"] if node else None


def get_entity_type_names(entity_type: str) -> list[str]:
    """Get all entity names of a given type."""
    return _TYPE_INDEX.get(entity_type, [])


def get_children(name: str) -> list[tuple[str, str, float]]:
    """
    Get all children (incoming relationships) for a concept.
    Returns [(child_name, rel_type, weight), ...]
    """
    key = name.lower()
    results: list[tuple[str, str, float]] = []
    for child_name, rel_type in _CHILD_INDEX.get(key, []):
        weight = REL_WEIGHTS.get(rel_type, 0.5)
        results.append((child_name, rel_type, weight))
    return results


def get_parents(name: str) -> list[tuple[str, float, str]]:
    """
    Get all parent relationships for a concept.
    Returns [(parent_name, weight, rel_type), ...]
    """
    key = name.lower()
    return _FWD_INDEX.get(key, [])


def traverse_up(
    name: str,
    max_depth: int = 2,
    min_weight: float = 0.0,
) -> list[tuple[str, float, list[str]]]:
    """
    Walk the KG upward from an entity to find ancestor concepts.
    Returns [(ancestor_name, cumulative_confidence, [path_entities]), ...]

    Example: "faiss"
      → [("vector_search_library", 1.0, ["faiss"]),
         ("information_retrieval", 0.7, ["faiss", "vector_search_library"]),
         ("dense_retrieval", 0.7, ["faiss", "vector_search_library"])]
    """
    key = name.lower()
    if key not in _NODES:
        return []

    visited: set[str] = set()
    results: dict[str, tuple[float, list[str]]] = {}

    def _walk(current: str, path: list[str], cum_weight: float, depth: int):
        if depth > max_depth or current in visited:
            return
        visited.add(current)

        for parent_name, weight, _rel in _FWD_INDEX.get(current, []):
            if weight < min_weight:
                continue
            # Skip stop nodes — they're too broad for inference
            if parent_name in _STOP_NODES:
                continue
            new_weight = cum_weight * weight
            new_path = path + [parent_name]
            if parent_name not in results or new_weight > results[parent_name][0]:
                results[parent_name] = (new_weight, new_path)
            _walk(parent_name, new_path, new_weight, depth + 1)

    _walk(key, [key], 1.0, 0)
    return [(name, w, p) for name, (w, p) in sorted(results.items(), key=lambda x: -x[1][0])]


def infer_concepts(
    entity_names: list[str],
    max_depth: int = 2,
    min_confidence: float = 0.3,
):
    """
    Given a list of entity names from a resume, infer broader concepts.

    Each entity walks up the KG. Multiple entities converging on the same
    parent reinforce that inference.

    Returns a list of InferredConcept sorted by confidence descending.
    """
    from app.understanding.schemas import InferredConcept

    concept_votes: dict[str, dict[str, Any]] = {}

    for entity in entity_names:
        ancestors = traverse_up(entity, max_depth=max_depth)
        for ancestor_name, confidence, path in ancestors:
            # Skip if the ancestor is literally one of the input entities
            if ancestor_name in [e.lower() for e in entity_names]:
                continue

            if ancestor_name not in concept_votes:
                concept_votes[ancestor_name] = {
                    "confidence": 0.0,
                    "evidence": [],
                }

            # Multiple paths reinforce confidence (diminishing returns)
            prev = concept_votes[ancestor_name]["confidence"]
            concept_votes[ancestor_name]["confidence"] = prev + confidence * (1 - prev)
            if entity.lower() not in concept_votes[ancestor_name]["evidence"]:
                concept_votes[ancestor_name]["evidence"].append(entity.lower())

    results = []
    for concept_name, data in concept_votes.items():
        confidence = round(min(data["confidence"], 1.0), 4)
        if confidence >= min_confidence:
            results.append(InferredConcept(
                name=concept_name,
                confidence=confidence,
                evidence=data["evidence"][:8],  # cap evidence list
            ))

    results.sort(key=lambda c: -c.confidence)
    return results


def get_coverage_v2(
    jd_concepts: list[str],
    resume_entity_names: list[str],
    exact_match_bonus: float = 0.15,
    inference_depth: int = 2,
) -> tuple[float, dict[str, Any]]:
    """
    Match JD concepts against resume entities using exact matches + KG inference.

    Returns (score, details) where details includes exact matches, inferred
    matches, and evidence.

    This replaces the old ontology.get_coverage() with a typed KG approach.
    """
    if not jd_concepts:
        return 1.0, {"exact": [], "inferred": [], "gaps": [], "note": "no jd concepts",
                      "jd_total": 0, "exact_matches": 0, "inferred_matches": 0, "gaps_count": 0}

    resume_lower = [e.lower() for e in resume_entity_names]
    jd_lower = [c.lower() for c in jd_concepts]

    exact_matches: list[str] = []
    inferred_matches: list[dict[str, Any]] = []
    gaps: list[str] = []

    # For each JD concept, check:
    # 1. Exact match in resume entities
    # 2. Inferred via KG from resume entities
    # 3. Gap
    inferred = infer_concepts(resume_lower, max_depth=inference_depth, min_confidence=0.3)
    inferred_names = {c.name.lower(): c for c in inferred}

    for jd_entity in jd_lower:
        if jd_entity in resume_lower:
            exact_matches.append(jd_entity)
        elif jd_entity in inferred_names:
            ic = inferred_names[jd_entity]
            inferred_matches.append({
                "concept": jd_entity,
                "confidence": ic.confidence,
                "evidence": ic.evidence,
            })
        else:
            gaps.append(jd_entity)

    total = len(jd_lower)
    exact_count = len(exact_matches)
    inferred_count = sum(
        1 for im in inferred_matches if im["confidence"] >= 0.5
    )

    # Score: exact + (inferred * confidence) weighted against total
    inferred_score = sum(
        im["confidence"] for im in inferred_matches if im["confidence"] >= 0.5
    )
    raw_score = (exact_count + inferred_score) / total
    bonus = exact_match_bonus * (exact_count / total) if total > 0 else 0
    final_score = min(raw_score + bonus, 1.0)

    details = {
        "exact": exact_matches,
        "inferred": inferred_matches,
        "gaps": gaps,
        "jd_total": total,
        "exact_matches": exact_count,
        "inferred_matches": len(inferred_matches),
        "gaps_count": len(gaps),
    }

    return round(final_score, 4), details


def match_by_type(
    jd_entities_by_type: dict[str, list[str]],
    resume_entities_by_type: dict[str, list[str]],
) -> dict[str, dict[str, Any]]:
    """
    Match entities by type (language→language, domain→domain, etc.).

    Returns per-type match scores and details.
    """
    results: dict[str, dict[str, Any]] = {}
    all_types = set(jd_entities_by_type) | set(resume_entities_by_type)

    for etype in all_types:
        jd_items = [e.lower() for e in jd_entities_by_type.get(etype, [])]
        resume_items = [e.lower() for e in resume_entities_by_type.get(etype, [])]

        if not jd_items:
            results[etype] = {"score": 1.0, "exact": [], "inferred": [], "gaps": []}
            continue

        score, details = get_coverage_v2(jd_items, resume_items)
        results[etype] = {**details, "score": score}

    return results


def expand_entity(text: str) -> list[str]:
    """
    Given raw text, find all KG entities mentioned in it.
    Used for pattern-based entity extraction when LLM isn't available.
    """
    text_lower = text.lower()
    found: list[str] = []
    for name in _NODES:
        if name in text_lower:
            found.append(name)
    return found
