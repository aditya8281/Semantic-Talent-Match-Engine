import logging

logger = logging.getLogger(__name__)

JD_TEMPLATES = {
    "DATA SCIENCE": (
        "Seeking a Data Scientist proficient in Python, machine learning, "
        "statistical analysis, and data visualization. Required: experience with "
        "pandas, scikit-learn, SQL, and model deployment. Knowledge of deep "
        "learning and A/B testing is a plus."
    ),
    "WEB DEVELOPER": (
        "Looking for a Web Developer with expertise in JavaScript, HTML, CSS, "
        "React or Angular, REST APIs, and responsive design. Full-stack "
        "experience with Node.js or Django preferred."
    ),
    "SOFTWARE ENGINEER": (
        "Hiring a Software Engineer skilled in system design, algorithms, data "
        "structures, and clean code practices. Proficiency in Python, Java, or "
        "C++ required. Experience with distributed systems and CI/CD pipelines."
    ),
    "MACHINE LEARNING ENGINEER": (
        "Seeking an ML Engineer with strong Python skills, experience in "
        "building and deploying ML models, knowledge of TensorFlow or PyTorch, "
        "and familiarity with MLOps practices including model monitoring and "
        "serving infrastructure."
    ),
    "DEVOPS ENGINEER": (
        "Looking for a DevOps Engineer with expertise in Docker, Kubernetes, "
        "CI/CD pipelines, infrastructure as code (Terraform), cloud platforms "
        "(AWS/GCP/Azure), and monitoring tools like Prometheus and Grafana."
    ),
    "DATA ANALYST": (
        "Hiring a Data Analyst skilled in SQL, Excel, Tableau or Power BI, "
        "statistical analysis, and data storytelling. Python or R experience "
        "preferred. Must translate business questions into data insights."
    ),
    "CLOUD ARCHITECT": (
        "Seeking a Cloud Architect with deep knowledge of AWS, Azure, or GCP "
        "services, cloud migration strategies, cost optimization, security "
        "best practices, and experience designing scalable, fault-tolerant systems."
    ),
    "PRODUCT MANAGER": (
        "Looking for a Product Manager with experience in product strategy, "
        "user research, roadmap planning, cross-functional team leadership, "
        "and data-driven decision making. Technical background preferred."
    ),
    "DATA ENGINEER": (
        "Hiring a Data Engineer proficient in ETL pipelines, data warehousing, "
        "Spark, Airflow, SQL and NoSQL databases, and cloud data services. "
        "Experience with streaming data and real-time processing is a plus."
    ),
    "BACKEND DEVELOPER": (
        "Seeking a Backend Developer with strong skills in server-side "
        "programming (Python, Java, Go, or Node.js), API design, database "
        "management, authentication, and performance optimization."
    ),
    "FRONTEND DEVELOPER": (
        "Looking for a Frontend Developer expert in React, TypeScript, "
        "responsive CSS, web accessibility, performance optimization, and "
        "modern frontend tooling like Next.js and Tailwind CSS."
    ),
    "FULL STACK DEVELOPER": (
        "Hiring a Full Stack Developer comfortable with both frontend and "
        "backend technologies: React, Node.js, databases, REST APIs, "
        "deployment, and cloud services. End-to-end feature ownership expected."
    ),
    "MOBILE DEVELOPER": (
        "Seeking a Mobile Developer with experience in iOS (Swift) or Android "
        "(Kotlin), cross-platform frameworks like React Native or Flutter, "
        "mobile UI/UX best practices, and app store deployment."
    ),
    "SECURITY ENGINEER": (
        "Looking for a Security Engineer skilled in penetration testing, "
        "vulnerability assessment, security architecture, SIEM tools, "
        "incident response, and compliance frameworks like SOC 2 and ISO 27001."
    ),
    "AI RESEARCHER": (
        "Hiring an AI Researcher with a strong background in deep learning, "
        "NLP, computer vision, or reinforcement learning. Proficiency in "
        "PyTorch/TensorFlow, publication record, and experience designing "
        "novel architectures required."
    ),
    "QA ENGINEER": (
        "Seeking a QA Engineer with expertise in test automation, manual "
        "testing, performance testing, CI/CD integration, bug tracking tools, "
        "and experience writing comprehensive test plans and test cases."
    ),
    "SYSTEMS ADMINISTRATOR": (
        "Looking for a Systems Administrator experienced in Linux/Windows "
        "server administration, network configuration, backup and recovery, "
        "user management, and security hardening."
    ),
    "DATABASE ADMINISTRATOR": (
        "Hiring a DBA with expertise in database installation, configuration, "
        "backup and recovery, performance tuning, replication, and migration. "
        "Experience with PostgreSQL, MySQL, Oracle, or SQL Server required."
    ),
    "NETWORK ENGINEER": (
        "Seeking a Network Engineer skilled in routing, switching, firewall "
        "configuration, network monitoring, VPNs, SD-WAN, and troubleshooting "
        "complex network issues. CCNP or equivalent certification preferred."
    ),
    "BUSINESS ANALYST": (
        "Looking for a Business Analyst with experience in requirements "
        "gathering, stakeholder management, process modeling, data analysis, "
        "and creating functional specifications. Agile experience preferred."
    ),
    "PROJECT MANAGER": (
        "Hiring a Project Manager skilled in Agile/Scrum methodologies, "
        "project planning, risk management, budget tracking, team facilitation, "
        "and stakeholder communication. PMP or CSM certification a plus."
    ),
    "TECHNICAL WRITER": (
        "Seeking a Technical Writer with experience creating API documentation, "
        "user guides, tutorials, and knowledge base articles. Familiarity with "
        "documentation tools, markdown, and version control workflows."
    ),
    "UX DESIGNER": (
        "Looking for a UX Designer with expertise in user research, wireframing, "
        "prototyping, usability testing, information architecture, and design "
        "tools like Figma or Sketch. Portfolio required."
    ),
    "GRAPHIC DESIGNER": (
        "Hiring a Graphic Designer skilled in Adobe Creative Suite, typography, "
        "brand identity, layout design, and digital illustration. Knowledge of "
        "motion graphics and video editing is a plus."
    ),
    "HR MANAGER": (
        "Seeking an HR Manager with experience in recruitment, employee "
        "relations, performance management, HRIS systems, compensation "
        "analysis, and labor law compliance. SHRM certification preferred."
    ),
    "FINANCIAL ANALYST": (
        "Looking for a Financial Analyst with expertise in financial modeling, "
        "forecasting, budgeting, variance analysis, and valuation. CFA or MBA "
        "preferred. Proficiency in Excel and SQL required."
    ),
    "MARKETING MANAGER": (
        "Hiring a Marketing Manager skilled in digital marketing, SEO/SEM, "
        "content strategy, social media management, campaign analytics, and "
        "marketing automation tools. Experience with brand strategy required."
    ),
}

DEFAULT_CATEGORIES = sorted(JD_TEMPLATES.keys())


def generate_job_descriptions(categories: list[str] | None = None) -> list[dict]:
    """Generate synthetic job descriptions from category templates."""
    categories = DEFAULT_CATEGORIES if categories is None else categories
    result = []
    for i, cat in enumerate(categories):
        template = JD_TEMPLATES.get(cat)
        if template is None:
            logger.warning(f"No template for category '{cat}', skipping")
            continue
        result.append({
            "id": f"jd_{i:03d}",
            "category": cat,
            "text": template,
        })
    logger.info(f"Generated {len(result)} job descriptions")
    return result
