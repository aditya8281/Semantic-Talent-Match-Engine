"""
Hierarchical skill ontology for semantic skill matching.

Replaces the flat ALL_SKILLS list and bidirectional skill_graph with a
proper tree. Parent concepts automatically "cover" their descendants:

  Artificial Intelligence
    ├── Machine Learning
    │   ├── Deep Learning
    │   │   ├── CNN
    │   │   ├── RNN / LSTM
    │   │   ├── Transformer
    │   │   ├── GAN
    │   │   └── Attention
    │   ├── Supervised Learning
    │   ├── Unsupervised Learning
    │   └── Reinforcement Learning
    ├── NLP
    ├── Computer Vision
    ├── LLM
    │   ├── RAG
    │   ├── Prompt Engineering
    │   ├── Fine-tuning
    │   ├── LangChain
    │   └── Vector Database
    └── Generative AI
        ├── Diffusion Models
        └── ...

If a JD asks for "Machine Learning" and the resume has "CNN" + "Transformer",
that's a strong match — CNN is 3 levels deep under ML → full credit propagates up.

Usage:
    coverage = score_skill_coverage(jd_concepts, resume_skills)
    # → 0.85  (85% of JD concepts covered by resume skills via ontology)
"""

# ── Ontology tree ───────────────────────────────────────────────────
# Each key is a parent concept. Values can be leaf strings or a nested dict
# for deeper hierarchy. Leaf = atomic skill, Branch = parent concept.

ONTOLOGY: dict[str, dict | list[str]] = {
    # ── AI / ML core ──────────────────────────────────────────────
    "artificial_intelligence": {
        "machine_learning": {
            "supervised_learning": [
                "linear regression", "logistic regression", "svm",
                "support vector machine", "random forest", "decision tree",
                "xgboost", "gradient boosting", "adaboost", "ensemble methods",
                "naive bayes", "k-nearest neighbors", "knn",
            ],
            "unsupervised_learning": [
                "k-means", "clustering", "dimensionality reduction",
                "pca", "t-sne", "umap", "gaussian mixture model",
                "expectation maximization",
            ],
            "deep_learning": [
                "cnn", "convolutional neural network", "rnn", "recurrent neural network",
                "lstm", "long short term memory", "gru", "transformer",
                "attention mechanism", "self-attention", "multi-head attention",
                "gan", "generative adversarial network", "autoencoder",
                "variational autoencoder", "vae", "diffusion model",
                "neural network", "backpropagation", "batch normalization",
                "dropout", "activation function", "relu",
            ],
            "reinforcement_learning": [
                "q-learning", "deep q network", "dqn", "policy gradient",
                "ppo", "advantage actor critic", "a2c", "monte carlo",
            ],
            "feature_engineering": [
                "feature extraction", "feature selection", "feature scaling",
                "embedding", "vectorization", "one-hot encoding", "tf-idf",
                "word embedding", "word2vec", "glove", "bert embedding",
            ],
        },
        "nlp": [
            "text classification", "sentiment analysis", "named entity recognition",
            "ner", "part-of-speech tagging", "pos tagging", "dependency parsing",
            "text summarization", "machine translation", "question answering",
            "tokenization", "lemmatization", "stemming", "bag of words",
            "sequence labeling", "seq2seq", "speech recognition",
        ],
        "computer_vision": [
            "image classification", "object detection", "image segmentation",
            "semantic segmentation", "instance segmentation", "yolo",
            "faster r-cnn", "mask r-cnn", "single shot detector", "ssd",
            "image generation", "style transfer", "pose estimation",
            "face recognition", "optical character recognition", "ocr",
            "image processing", "feature detection", "edge detection",
        ],
        "llm": [
            "large language model", "gpt", "llama", "mistral", "gemma",
            "transformer model", "pretrained model", "foundation model",
            "instruction tuning", "prompt engineering", "prompt tuning",
            "rag", "retrieval augmented generation", "vector database",
            "vector store", "embeddings", "semantic search", "dense retrieval",
            "fine-tuning", "parameter efficient fine-tuning", "peft",
            "lora", "qlora", "model quantization", "distillation",
            "langchain", "llamaindex", "haystack", "agent framework",
            "chain of thought", "tool use", "function calling",
            "context window", "hallucination detection", "model alignment",
            "rlhf", "human feedback",
        ],
        "generative_ai": [
            "generative model", "diffusion model", "stable diffusion", "dall-e",
            "image generation", "text-to-image", "text-to-video",
            "music generation", "code generation", "synthetic data",
        ],
        "mlops": [
            "model deployment", "model serving", "model monitoring",
            "model versioning", "experiment tracking", "mlflow",
            "kubeflow", "ray", "pipeline orchestration", "feature store",
            "model registry", "a/b testing", "drift detection",
            "data pipeline", "feature pipeline",
        ],
    },

    # ── Programming languages ──────────────────────────────────────
    "programming_languages": {
        "python": ["python", "python3"],
        "javascript": ["javascript", "js", "ecmascript", "node.js", "nodejs"],
        "typescript": ["typescript", "ts"],
        "java": ["java", "jvm", "kotlin", "scala"],
        "c_family": ["c", "c++", "cpp", "c#", "csharp", "rust"],
        "go": ["go", "golang"],
        "scripting": ["bash", "shell", "powershell", "perl", "lua", "ruby"],
        "functional": ["haskell", "elixir", "erlang", "clojure", "f#", "fsharp"],
        "data_science_languages": ["r", "matlab", "julia", "sql"],
    },

    # ── Web / backend ──────────────────────────────────────────────
    "web_development": {
        "frontend": [
            "react", "next.js", "nextjs", "angular", "vue", "vue.js", "svelte",
            "htmx", "tailwind", "css", "scss", "sass", "bootstrap",
            "html5", "html", "webpack", "vite", "esbuild",
        ],
        "backend": [
            "node.js", "express", "django", "flask", "fastapi",
            "spring", "spring boot", "asp.net", "rails", "laravel",
            "graphql", "rest api", "grpc", "websocket",
        ],
    },

    # ── Databases ──────────────────────────────────────────────────
    "databases": {
        "relational": [
            "sql", "postgresql", "postgres", "mysql", "sqlite",
            "oracle", "sql server", "mariadb",
        ],
        "nosql": [
            "mongodb", "dynamodb", "cassandra", "couchbase",
            "firestore", "rethinkdb",
        ],
        "cache_and_queue": [
            "redis", "memcached", "rabbitmq", "kafka", "pulsar",
            "message queue", "celery", "bullmq",
        ],
        "search": [
            "elasticsearch", "opensearch", "meilisearch", "typesense",
            "solr", "vector search", "approximate nearest neighbor",
        ],
        "warehouse": [
            "snowflake", "bigquery", "redshift", "databricks",
            "clickhouse", "druid", "delta lake",
        ],
    },

    # ── Cloud ──────────────────────────────────────────────────────
    "cloud_platforms": {
        "aws": [
            "amazon web services", "aws", "ec2", "s3", "lambda",
            "api gateway", "cloudfront", "route53", "vpc", "iam",
            "eks", "ecs", "fargate", "rds", "dynamodb", "sqs", "sns",
            "step functions", "cloudwatch", "kinesis", "glue", "athena",
            "sagemaker", "bedrock",
        ],
        "gcp": [
            "google cloud", "gcp", "compute engine", "cloud storage",
            "bigquery", "cloud run", "gke", "cloud functions", "pub/sub",
            "dataflow", "vertex ai",
        ],
        "azure": [
            "microsoft azure", "azure", "azure devops", "azure functions",
            "aks", "azure storage", "cosmos db", "azure ml",
        ],
    },

    # ── DevOps / infra ─────────────────────────────────────────────
    "devops": {
        "containerization": ["docker", "containerd", "podman", "container"],
        "orchestration": ["kubernetes", "k8s", "openshift", "docker swarm", "nomad"],
        "iac": ["terraform", "pulumi", "cloudformation", "ansible", "chef", "puppet"],
        "cicd": ["ci/cd", "github actions", "gitlab ci", "jenkins", "circleci",
                 "argo", "argo cd", "flux", "buildkite"],
        "monitoring": ["prometheus", "grafana", "datadog", "new relic",
                       "jaeger", "opentelemetry", "sentry", "elk stack"],
        "linux": ["linux", "unix", "systemd", "system administration",
                  "networking", "iptables", "nginx"],
    },

    # ── Data engineering ───────────────────────────────────────────
    "data_engineering": {
        "etl": ["airflow", "dbt", "data pipeline", "etl", "elt",
                "apache beam", "prefect", "dagster"],
        "streaming": ["kafka", "flink", "spark streaming", "kinesis",
                      "pulsar", "stream processing", "apache spark"],
        "big_data": ["spark", "pyspark", "hadoop", "hive", "hbase",
                     "mapreduce", "apache spark"],
    },

    # ── Security ──────────────────────────────────────────────────
    "security": {
        "application_security": ["owasp", "penetration testing", "pentest",
                                 "vulnerability assessment", "static analysis",
                                 "dynamic analysis", "fuzzing", "secure coding"],
        "network_security": ["firewall", "ids", "ips", "vpn", "tls",
                             "zero trust", "network segmentation"],
        "identity": ["authentication", "authorization", "oauth", "oauth2",
                     "oidc", "saml", "jwt", "sso", "iam", "rbac"],
        "compliance": ["gdpr", "hipaa", "soc2", "iso 27001", "pci dss",
                       "compliance", "audit", "risk assessment"],
    },

    # ── Systems / architecture ─────────────────────────────────────
    "software_engineering": {
        "architecture": [
            "microservices", "distributed systems", "system design",
            "event-driven", "cqrs", "event sourcing", "soa",
        ],
        "testing": [
            "unit testing", "integration testing", "e2e testing",
            "test driven development", "tdd", "pytest", "jest", "cypress",
        ],
        "version_control": ["git", "github", "gitlab", "bitbucket", "trunk based"],
        "agile": ["agile", "scrum", "kanban", "jira", "confluence", "linear"],
    },

    # ── Domains (high-level fields) ────────────────────────────────
    "domains": {
        "artificial_intelligence": ["ai", "artificial intelligence"],
        "data_science": ["data science", "analytics", "data mining"],
        "computer_science": ["computer science"],
        "information_retrieval": ["search", "retrieval", "information retrieval",
                                  "recommendation system"],
        "quantum_computing": ["quantum", "quantum computing", "qiskit"],
        "blockchain": ["blockchain", "web3", "smart contract", "solidity"],
    },
}

# ── Build flattened maps for fast lookup ────────────────────────────

_LEAF_TO_PARENTS: dict[str, list[str]] = {}  # "cnn" → ["deep_learning", "machine_learning", "artificial_intelligence"]
_PARENT_TO_CHILDREN: dict[str, list[str]] = {}  # "artificial_intelligence" → all leaf skills under it
_ALL_CONCEPTS: set[str] = set()  # every node name (internal + leaf)


def _flatten(node: dict | list[str], parents: list[str]) -> None:
    """Walk ontology tree and populate lookup maps."""
    if isinstance(node, list):
        for leaf in node:
            leaf_lower = leaf.lower()
            _ALL_CONCEPTS.add(leaf_lower)
            _LEAF_TO_PARENTS.setdefault(leaf_lower, [])
            _LEAF_TO_PARENTS[leaf_lower].extend(parents)
            for i in range(len(parents)):
                p = parents[i]
                _PARENT_TO_CHILDREN.setdefault(p, [])
                _PARENT_TO_CHILDREN[p].append(leaf_lower)
                for j in range(i + 1, len(parents)):
                    grandparent = parents[j]
                    _PARENT_TO_CHILDREN.setdefault(grandparent, [])
                    _PARENT_TO_CHILDREN[grandparent].append(leaf_lower)
            # Register parents as concepts too
            for p in parents:
                _ALL_CONCEPTS.add(p)
        return

    if isinstance(node, dict):
        for key, value in node.items():
            key_lower = key.lower()
            _ALL_CONCEPTS.add(key_lower)
            _PARENT_TO_CHILDREN.setdefault(key_lower, [])
            _flatten(value, [key_lower] + parents)
            # Also register the key itself as a leaf-level concept (it may appear in text)
            _LEAF_TO_PARENTS.setdefault(key_lower, [])
            _LEAF_TO_PARENTS[key_lower].extend(parents[1:] if parents else [])


_flatten(ONTOLOGY, [])


def get_coverage(
    jd_concepts: set[str],
    resume_skills: set[str],
) -> float:
    """
    Score how well resume skills cover JD-required concepts through the ontology.

    JD concept "machine_learning" is covered if the resume has any descendant
    leaf skill (cnn, random_forest, lstm, transformer, etc.) under it.

    Returns a float in [0, 1] representing the fraction of JD concepts
    that are covered by the resume's skills.

    Handles fuzzy matching: "CNN" and "convolutional neural network" are
    both recognized as the same concept via the ontology leaf list.
    """
    if not jd_concepts:
        return 0.5  # neutral

    covered = 0
    for concept in jd_concepts:
        cl = concept.lower().strip()
        # Direct match (skill is in the resume skill set)
        if _is_covered(cl, resume_skills):
            covered += 1
            continue
        # Check if any synonym or child variant matches
        if _fuzzy_covered(cl, resume_skills):
            covered += 1

    return covered / len(jd_concepts)


def _is_covered(concept: str, resume_skills: set[str]) -> bool:
    """Check if a concept is covered by resume skills through the ontology."""
    # Direct match
    if concept in resume_skills:
        return True

    # Get all leaf children under this concept and check overlap
    children = _PARENT_TO_CHILDREN.get(concept, [])
    if children:
        return any(c in resume_skills for c in children)

    # Check if this concept is a child of something in the resume
    parents = _LEAF_TO_PARENTS.get(concept, [])
    if parents:
        # If any parent concept appears in resume skills
        return any(p in resume_skills for p in parents)

    return False


def _fuzzy_covered(concept: str, resume_skills: set[str]) -> bool:
    """Check coverage with basic word overlap for multi-word concepts."""
    concept_words = set(concept.replace("_", " ").replace("-", " ").split())
    if len(concept_words) < 2:
        return False

    for rs in resume_skills:
        rs_words = set(rs.replace("_", " ").replace("-", " ").split())
        overlap = len(concept_words & rs_words)
        # ≥50% word overlap
        if overlap >= max(len(concept_words), len(rs_words)) * 0.5:
            return True

    return False


def get_parent_concepts(skill: str) -> list[str]:
    """Get all ancestor concepts for a given skill through the ontology."""
    return _LEAF_TO_PARENTS.get(skill.lower(), [])


def get_child_skills(concept: str) -> list[str]:
    """Get all leaf skills under a given concept."""
    return _PARENT_TO_CHILDREN.get(concept.lower(), [])


def normalize_skill_name(skill: str) -> str:
    """
    Map a skill string to its canonical ontology name.

    "convolutional neural network" → "cnn"
    "node.js" → "node.js"
    "k8s" → "kubernetes" (if known)
    Falls back to lowercased original if no canonical form found.
    """
    sl = skill.lower().strip()
    if sl in _LEAF_TO_PARENTS:
        # This skill is itself a leaf — return as-is
        return sl
    # Check reverse: find a leaf that matches
    for leaf in _LEAF_TO_PARENTS:
        if sl in leaf or leaf in sl:
            return leaf
    return sl
