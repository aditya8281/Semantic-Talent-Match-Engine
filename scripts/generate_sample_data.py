#!/usr/bin/env python3
"""Generate 100 sample resumes across all 27 categories for offline/demo use."""

import csv
import random
import sys
from pathlib import Path

random.seed(42)

SAMPLE_DATA_PATH = Path(__file__).parent.parent / "backend" / "data" / "sample" / "sample_resumes.csv"

CATEGORIES = [
    "AI RESEARCHER", "BACKEND DEVELOPER", "BUSINESS ANALYST", "CLOUD ARCHITECT",
    "DATA ANALYST", "DATA ENGINEER", "DATA SCIENCE", "DATABASE ADMINISTRATOR",
    "DEVOPS ENGINEER", "FINANCIAL ANALYST", "FRONTEND DEVELOPER", "FULL STACK DEVELOPER",
    "GRAPHIC DESIGNER", "HR MANAGER", "MACHINE LEARNING ENGINEER", "MARKETING MANAGER",
    "MOBILE DEVELOPER", "NETWORK ENGINEER", "PRODUCT MANAGER", "PROJECT MANAGER",
    "QA ENGINEER", "SECURITY ENGINEER", "SOFTWARE ENGINEER", "SYSTEMS ADMINISTRATOR",
    "TECHNICAL WRITER", "UX DESIGNER", "WEB DEVELOPER",
]

SKILL_POOLS = {
    "DATA SCIENCE": ["python", "machine learning", "statistics", "pandas", "scikit-learn", "sql", "deep learning", "tensorflow", "data visualization", "nlp", "a/b testing"],

    "AI RESEARCHER": ["deep learning", "pytorch", "tensorflow", "nlp", "computer vision", "reinforcement learning", "python", "c++", "mathematics", "research methodology"],

    "SOFTWARE ENGINEER": ["python", "java", "c++", "algorithms", "data structures", "system design", "git", "ci/cd", "agile", "rest apis"],

    "WEB DEVELOPER": ["javascript", "html", "css", "react", "angular", "node.js", "rest apis", "responsive design", "git", "typescript"],

    "FRONTEND DEVELOPER": ["react", "typescript", "javascript", "css", "html", "next.js", "tailwind css", "web accessibility", "responsive design", "webpack"],

    "BACKEND DEVELOPER": ["python", "java", "go", "node.js", "api design", "postgresql", "redis", "docker", "authentication", "rest apis"],

    "FULL STACK DEVELOPER": ["react", "node.js", "python", "javascript", "postgresql", "rest apis", "docker", "aws", "git", "typescript"],

    "MACHINE LEARNING ENGINEER": ["python", "tensorflow", "pytorch", "mlops", "docker", "model deployment", "scikit-learn", "sql", "aws", "feature engineering"],

    "DEVOPS ENGINEER": ["docker", "kubernetes", "terraform", "ci/cd", "aws", "linux", "ansible", "prometheus", "grafana", "jenkins"],

    "DATA ANALYST": ["sql", "excel", "tableau", "power bi", "python", "statistics", "data visualization", "r", "etl", "business intelligence"],

    "DATA ENGINEER": ["python", "sql", "spark", "airflow", "etl", "data warehousing", "kafka", "aws", "postgresql", "hadoop"],

    "MOBILE DEVELOPER": ["swift", "kotlin", "react native", "flutter", "ios", "android", "rest apis", "git", "ci/cd", "app store deployment"],

    "SECURITY ENGINEER": ["penetration testing", "vulnerability assessment", "security architecture", "siem", "incident response", "python", "linux", "network security", "compliance", "cryptography"],

    "QA ENGINEER": ["test automation", "selenium", "pytest", "manual testing", "performance testing", "ci/cd", "bug tracking", "jira", "api testing", "load testing"],

    "SYSTEMS ADMINISTRATOR": ["linux", "windows server", "network configuration", "backup recovery", "bash", "python", "ansible", "monitoring", "vmware", "active directory"],

    "DATABASE ADMINISTRATOR": ["postgresql", "mysql", "oracle", "performance tuning", "backup recovery", "replication", "sql", "database design", "migration", "monitoring"],

    "NETWORK ENGINEER": ["routing", "switching", "firewall", "network monitoring", "vpn", "sd-wan", "ccnp", "tcp/ip", "dns", "load balancing"],

    "CLOUD ARCHITECT": ["aws", "azure", "gcp", "cloud migration", "cost optimization", "terraform", "kubernetes", "microservices", "security", "high availability"],

    "PRODUCT MANAGER": ["product strategy", "user research", "roadmap planning", "agile", "a/b testing", "data analysis", "stakeholder management", "jira", "cross-functional leadership"],

    "PROJECT MANAGER": ["agile", "scrum", "project planning", "risk management", "stakeholder communication", "jira", "pmp", "budget tracking", "team facilitation", "ms project"],

    "BUSINESS ANALYST": ["requirements gathering", "stakeholder management", "process modeling", "data analysis", "sql", "excel", "agile", "functional specifications", "visio", "jira"],

    "TECHNICAL WRITER": ["api documentation", "user guides", "markdown", "git", "technical editing", "information architecture", "documentation tools", "snagit", "xml", "instructional design"],

    "UX DESIGNER": ["user research", "wireframing", "prototyping", "usability testing", "figma", "sketch", "information architecture", "interaction design", "design systems", "visual design"],

    "GRAPHIC DESIGNER": ["adobe photoshop", "adobe illustrator", "typography", "brand identity", "layout design", "digital illustration", "indesign", "motion graphics", "figma", "color theory"],

    "HR MANAGER": ["recruitment", "employee relations", "performance management", "hrms", "compensation analysis", "labor law", "onboarding", "benefits administration", "shrm", "workday"],

    "FINANCIAL ANALYST": ["financial modeling", "forecasting", "budgeting", "variance analysis", "valuation", "excel", "sql", "quickbooks", "cfa", "risk analysis"],

    "MARKETING MANAGER": ["digital marketing", "seo", "sem", "content strategy", "social media", "campaign analytics", "marketing automation", "hubspot", "google analytics", "brand strategy"],
}

EDUCATION_OPTIONS = [
    "Bachelor of Science in Computer Science",
    "Master of Science in Computer Science",
    "Bachelor of Technology in Information Technology",
    "Master of Technology in Data Science",
    "Bachelor of Engineering in Software Engineering",
    "PhD in Artificial Intelligence",
    "Bachelor of Arts in Mathematics",
    "Master of Business Administration",
    "Bachelor of Science in Electrical Engineering",
    "Master of Science in Data Analytics",
]

EXPERIENCE_TEMPLATES = [
    "{years}+ years of experience in {field}. Worked at {company} building {thing}.",
    "{years} years in {field} roles. Led {team_size} person team delivering {project}.",
    "Experienced {field} professional with {years}+ years building {thing} at {company}.",
]

COMPANIES = ["Google", "Microsoft", "Amazon", "Meta", "Apple", "Netflix", "Uber", "Airbnb",
             "Stripe", "Twitter", "LinkedIn", "Salesforce", "Adobe", "Spotify", "Palantir",
             "Databricks", "Snowflake", "HashiCorp", "Shopify", "Square"]


def generate_resume(cat: str, idx: int) -> dict:
    skills = random.sample(SKILL_POOLS[cat], min(random.randint(4, 9), len(SKILL_POOLS[cat])))
    edu = random.choice(EDUCATION_OPTIONS)
    years = random.randint(1, 12)
    company = random.choice(COMPANIES)
    projects = [f"{'Led' if i == 0 else 'Contributed to'} {p} using {', '.join(random.sample(skills, 2))}"
                for i, p in enumerate(["data pipeline", "recommendation system", "web platform", "API service", "dashboard", "automation tool"][:random.randint(2, 4)])]
    certs = [f"{s.upper()} Certification" for s in random.sample(skills, min(2, len(skills)))]
    template = random.choice(EXPERIENCE_TEMPLATES)
    experience = template.format(
        years=years,
        field=cat.replace("_", " ").title(),
        company=company,
        thing=f"{'scalable' if random.random() > 0.5 else 'distributed'} {random.choice(['systems', 'services', 'platforms', 'solutions'])}",
        team_size=random.randint(2, 15),
        project=random.choice(["cost optimization", "feature development", "process automation", "infrastructure migration"]),
    )
    return {
        "ID": f"sample_{idx:04d}",
        "Category": cat,
        "Skills": ", ".join(skills),
        "Education": edu,
        "Experience": experience,
        "Certifications": "; ".join(certs),
        "Projects": ". ".join(projects),
    }


def main():
    SAMPLE_DATA_PATH.parent.mkdir(parents=True, exist_ok=True)
    resumes = []
    cat_counts = {c: max(3, 4 if random.random() > 0.3 else 3) for c in CATEGORIES}
    idx = 0
    for cat, count in cat_counts.items():
        for _ in range(count):
            resumes.append(generate_resume(cat, idx))
            idx += 1
    # Shuffle so categories aren't grouped
    random.shuffle(resumes)
    fieldnames = ["ID", "Category", "Skills", "Education", "Experience", "Certifications", "Projects"]
    with open(SAMPLE_DATA_PATH, "w", newline="") as f:
        writer = csv.DictWriter(f, fieldnames=fieldnames)
        writer.writeheader()
        writer.writerows(resumes)
    print(f"Generated {len(resumes)} sample resumes to {SAMPLE_DATA_PATH}")


if __name__ == "__main__":
    main()
