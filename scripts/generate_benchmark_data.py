#!/usr/bin/env python3
"""Generate ~4500 synthetic resumes for benchmarking.

Outputs a CSV compatible with the sample_resumes format but at 50x scale.
Skills are shuffled per category so each resume is unique yet realistic.
"""

import csv
import random
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent.parent / "backend"))

random.seed(42)

OUTPUT_PATH = Path(__file__).parent.parent / "backend" / "data" / "processed" / "benchmark_resumes.csv"
TARGET_COUNT = 4500

# Per-category skill pools — drawn from real job postings
SKILL_POOLS = {
    "DATA SCIENCE": [
        "python", "r", "sql", "pandas", "scikit-learn", "tensorflow", "pytorch",
        "statistics", "machine learning", "deep learning", "nlp", "data visualization",
        "tableau", "power bi", "excel", "jupyter", "feature engineering",
        "a/b testing", "regression", "classification", "clustering",
    ],
    "DATA ENGINEER": [
        "python", "sql", "spark", "airflow", "kafka", "etl", "postgresql",
        "snowflake", "bigquery", "dbt", "docker", "kubernetes", "terraform",
        "data pipeline", "data warehousing", "hadoop", "aws", "redshift",
    ],
    "MACHINE LEARNING ENGINEER": [
        "python", "pytorch", "tensorflow", "mlops", "docker", "kubernetes",
        "aws", "scikit-learn", "sql", "model deployment", "ci/cd", "terraform",
        "feature engineering", "data pipeline", "monitoring", "mlflow",
    ],
    "DEVOPS ENGINEER": [
        "docker", "kubernetes", "terraform", "ansible", "aws", "gcp", "azure",
        "ci/cd", "jenkins", "github actions", "linux", "prometheus", "grafana",
        "helm", "argo", "python", "bash", "git", "nginx",
    ],
    "BACKEND DEVELOPER": [
        "python", "java", "go", "node.js", "typescript", "postgresql", "mysql",
        "redis", "docker", "aws", "rest api", "graphql", "grpc", "microservices",
        "kafka", "rabbitmq", "kubernetes", "git",
    ],
    "FRONTEND DEVELOPER": [
        "react", "typescript", "javascript", "css", "html", "next.js", "vue",
        "tailwind", "sass", "webpack", "vite", "jest", "cypress", "rest api",
        "graphql", "accessibility", "responsive design", "git",
    ],
    "FULL STACK DEVELOPER": [
        "react", "next.js", "typescript", "javascript", "node.js", "python",
        "postgresql", "prisma", "docker", "aws", "tailwind", "rest api",
        "graphql", "git", "ci/cd", "jest", "css",
    ],
    "SECURITY ENGINEER": [
        "penetration testing", "vulnerability assessment", "siem", "python",
        "bash", "linux", "network security", "incident response", "compliance",
        "aws security", "encryption", "authentication", "oauth", "devsecops",
    ],
    "DATA ANALYST": [
        "sql", "excel", "tableau", "power bi", "python", "r", "statistics",
        "data visualization", "looker", "google analytics", "a/b testing",
        "pandas", "jupyter", "data cleaning",
    ],
    "SOFTWARE ENGINEER": [
        "python", "java", "c++", "go", "javascript", "typescript", "algorithms",
        "data structures", "system design", "git", "ci/cd", "docker", "aws",
        "rest api", "postgresql", "redis", "kafka",
    ],
    "CLOUD ARCHITECT": [
        "aws", "gcp", "azure", "terraform", "kubernetes", "docker", "linux",
        "networking", "security", "microservices", "serverless", "lambda",
        "cloud computing", "ci/cd", "python", "bash",
    ],
    "MOBILE DEVELOPER": [
        "swift", "kotlin", "react native", "flutter", "java", "android",
        "ios", "rest api", "graphql", "git", "firebase", "app store",
    ],
    "QA ENGINEER": [
        "selenium", "cypress", "jest", "pytest", "python", "javascript",
        "automation", "ci/cd", "docker", "api testing", "load testing",
        "manual testing", "test planning", "jira",
    ],
    "PRODUCT MANAGER": [
        "product strategy", "user research", "a/b testing", "analytics",
        "agile", "scrum", "jira", "stakeholder management", "roadmapping",
        "sql", "excel", "data analysis", "communication",
    ],
    "UX DESIGNER": [
        "figma", "sketch", "user research", "prototyping", "wireframing",
        "user testing", "interaction design", "visual design", "html", "css",
        "accessibility", "design systems", "responsive design",
    ],
}

CERTIFICATIONS = {
    "DATA SCIENCE": "TensorFlow Developer Certificate; AWS Certified Data Analytics",
    "DATA ENGINEER": "Google Professional Data Engineer; AWS Certified Big Data",
    "MACHINE LEARNING ENGINEER": "AWS Certified ML Specialty; TensorFlow Developer",
    "DEVOPS ENGINEER": "AWS Certified DevOps Engineer; CKA",
    "BACKEND DEVELOPER": "AWS Certified Developer; MongoDB Associate Developer",
    "FRONTEND DEVELOPER": "Meta Front-End Developer; AWS Certified Developer",
    "FULL STACK DEVELOPER": "AWS Certified Developer; Meta Full-Stack Developer",
    "SECURITY ENGINEER": "CISSP; CEH; CompTIA Security+",
    "DATA ANALYST": "Google Data Analytics; Tableau Desktop Specialist",
    "SOFTWARE ENGINEER": "AWS Certified Developer; Google Professional Cloud Developer",
    "CLOUD ARCHITECT": "AWS Solutions Architect Professional; GCP Professional Architect",
    "MOBILE DEVELOPER": "Google Associate Android Developer; Apple iOS Developer",
    "QA ENGINEER": "ISTQB Certified Tester; AWS Certified Developer",
    "PRODUCT MANAGER": "CSPO; Pragmatic Institute Certified",
    "UX DESIGNER": "Google UX Design; NN/g UX Certified",
}

EXPERIENCE_TEMPLATES = [
    "Experienced {role} professional with {years}+ years building scalable systems at {company}.",
    "Senior {role} with {years}+ years of experience delivering high-impact solutions.",
    "{role} specialist with {years} years driving technical initiatives at {company}.",
    "Results-driven {role} with {years}+ years in fast-paced environments.",
]

COMPANIES = [
    "Google", "Amazon", "Microsoft", "Meta", "Apple", "Netflix", "Uber",
    "Airbnb", "Stripe", "Palantir", "Spotify", "Twitter", "LinkedIn",
    "Salesforce", "Oracle", "IBM", "Cisco", "Intel", "Nvidia", "Tesla",
    "Shopify", "Datadog", "Snowflake", "Cloudflare", "Coinbase",
]

EDUCATION_LEVELS = [
    "Bachelor of Engineering in {field}",
    "Master of Science in {field}",
    "Bachelor of Science in {field}",
    "Master of Engineering in {field}",
    "PhD in {field}",
    "Bachelor of Technology in {field}",
]

FIELDS = {
    "DATA SCIENCE": "Data Science",
    "DATA ENGINEER": "Computer Engineering",
    "MACHINE LEARNING ENGINEER": "Machine Learning",
    "DEVOPS ENGINEER": "Computer Science",
    "BACKEND DEVELOPER": "Software Engineering",
    "FRONTEND DEVELOPER": "Computer Science",
    "FULL STACK DEVELOPER": "Software Engineering",
    "SECURITY ENGINEER": "Cybersecurity",
    "DATA ANALYST": "Statistics",
    "SOFTWARE ENGINEER": "Computer Science",
    "CLOUD ARCHITECT": "Computer Engineering",
    "MOBILE DEVELOPER": "Software Engineering",
    "QA ENGINEER": "Computer Science",
    "PRODUCT MANAGER": "Business Administration",
    "UX DESIGNER": "Human-Computer Interaction",
}

PROJECT_TEMPLATES = [
    "Led {project} using {skills}. Contributed to {project2} using {skills2}.",
    "Architected {project} with {skills}. Built {project2} leveraging {skills2}.",
    "Designed and implemented {project} using {skills}. Delivered {project2} with {skills2}.",
]

PROJECT_TYPES = [
    "data pipeline", "recommendation system", "web platform", "API service",
    "microservice architecture", "real-time analytics dashboard",
    "machine learning model", "cloud migration", "CI/CD pipeline",
    "monitoring system", "authentication service", "search engine",
    "data warehouse", "mobile application", "internal developer platform",
]


def pick_skills(category: str, min_skills: int = 4, max_skills: int = 9) -> str:
    pool = SKILL_POOLS.get(category, SKILL_POOLS["SOFTWARE ENGINEER"])
    n = random.randint(min_skills, min(max_skills, len(pool)))
    return ", ".join(random.sample(pool, n))


def pick_experience(category: str) -> str:
    role = category.lower().replace("_", " ").title()
    role_label = role if "Engineer" in role or "Developer" in role or "Architect" in role or "Manager" in role or "Analyst" in role or "Designer" in role else f"{role} Engineer"
    years = random.choice([2, 3, 4, 5, 6, 7, 8, 10, 12, 15])
    company = random.choice(COMPANIES)
    tpl = random.choice(EXPERIENCE_TEMPLATES)
    return tpl.format(role=role_label, years=years, company=company)


def pick_education(category: str) -> str:
    field = FIELDS.get(category, "Computer Science")
    tpl = random.choice(EDUCATION_LEVELS)
    return tpl.format(field=field)


def pick_projects(category: str) -> str:
    pool = SKILL_POOLS.get(category, SKILL_POOLS["SOFTWARE ENGINEER"])
    skills_1 = ", ".join(random.sample(pool, min(3, len(pool))))
    skills_2 = ", ".join(random.sample(pool, min(3, len(pool))))
    tpl = random.choice(PROJECT_TEMPLATES)
    return tpl.format(
        project=random.choice(PROJECT_TYPES),
        project2=random.choice(PROJECT_TYPES),
        skills=skills_1,
        skills2=skills_2,
    )


def generate() -> list[dict]:
    categories = list(SKILL_POOLS.keys())
    # Distribute resumes across categories proportionally
    per_category = max(1, TARGET_COUNT // len(categories))
    resumes = []

    for i in range(TARGET_COUNT):
        cat = categories[i % len(categories)]
        resumes.append({
            "ID": f"bench_{i:06d}",
            "Category": cat,
            "Skills": pick_skills(cat),
            "Education": pick_education(cat),
            "Experience": pick_experience(cat),
            "Certifications": CERTIFICATIONS.get(cat, ""),
            "Projects": pick_projects(cat),
        })

    random.shuffle(resumes)
    return resumes


def main():
    OUTPUT_PATH.parent.mkdir(parents=True, exist_ok=True)
    resumes = generate()
    with open(OUTPUT_PATH, "w", newline="") as f:
        writer = csv.DictWriter(f, fieldnames=[
            "ID", "Category", "Skills", "Education", "Experience",
            "Certifications", "Projects",
        ])
        writer.writeheader()
        writer.writerows(resumes)
    print(f"Generated {len(resumes)} benchmark resumes → {OUTPUT_PATH}")


if __name__ == "__main__":
    main()
