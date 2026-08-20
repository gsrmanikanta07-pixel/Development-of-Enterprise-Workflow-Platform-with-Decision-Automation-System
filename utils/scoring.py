# ============================================================
# DETERMINISTIC PROFILE SCORING
#
# Powers the radar chart and readiness gauge with numbers
# computed directly from the student's skill list, not parsed
# out of LLM prose. This keeps the visuals stable and honest
# even if the agent's wording changes between runs.
#
# The decision_agent's narrative "Readiness Score: XX/100" is
# still the primary, LLM-reasoned score shown in chat; the
# gauge uses that when available and only falls back to the
# computed score if the text can't be parsed (e.g. model
# skipped the field).
# ============================================================

import re

# ------------------------------------------------------------
# ROLE -> CATEGORY -> EXPECTED SKILLS
#
# Deliberately mirrors the role-specific guidance already used
# in skill_gap_agent.py so the radar chart's categories agree
# with what the LLM is reasoning about for the same role.
# Keep both lists in sync if you edit one.
# ------------------------------------------------------------
ROLE_SKILL_MAP = {
    "software engineer": {
        "Programming & DSA": ["python", "java", "c++", "c", "dsa", "data structures", "algorithms", "oop"],
        "Databases": ["sql", "mysql", "postgresql", "mongodb", "database design"],
        "Web/APIs": ["rest api", "django", "flask", "spring", "node.js", "react", "fastapi"],
        "Tools & Practices": ["git", "github", "testing", "unit testing", "ci/cd", "docker"],
        "Projects & Systems": ["system design", "projects", "microservices"],
    },
    "data scientist": {
        "Programming": ["python", "r"],
        "Statistics & ML": ["statistics", "machine learning", "deep learning", "scikit-learn", "tensorflow", "pytorch"],
        "Data Handling": ["sql", "pandas", "numpy", "data cleaning"],
        "Visualization": ["matplotlib", "seaborn", "power bi", "tableau"],
        "Projects": ["projects", "kaggle", "research"],
    },
    "data analyst": {
        "Querying": ["sql", "excel"],
        "Statistics": ["statistics", "data analysis"],
        "Visualization": ["power bi", "tableau", "matplotlib"],
        "Programming": ["python", "r"],
        "Business Context": ["business analysis", "reporting"],
    },
    "cybersecurity analyst": {
        "Networking": ["networking", "tcp/ip", "firewalls"],
        "OS & Systems": ["linux", "windows server"],
        "Security Fundamentals": ["security fundamentals", "vulnerability assessment", "penetration testing"],
        "Tools": ["siem", "wireshark", "nmap"],
        "Response": ["incident response", "risk assessment"],
    },
    "cloud engineer": {
        "Cloud Platforms": ["aws", "azure", "gcp", "cloud"],
        "OS & Networking": ["linux", "networking"],
        "Containers": ["docker", "kubernetes", "containers"],
        "Automation": ["terraform", "ansible", "iac"],
        "DevOps": ["ci/cd", "devops"],
    },
    "devops engineer": {
        "Linux & Scripting": ["linux", "bash", "python"],
        "Version Control": ["git", "github"],
        "CI/CD": ["ci/cd", "jenkins", "github actions"],
        "Containers & Orchestration": ["docker", "kubernetes"],
        "Cloud & IaC": ["aws", "azure", "terraform"],
    },
    "web developer": {
        "Frontend": ["html", "css", "javascript", "react", "vue"],
        "Backend": ["node.js", "django", "flask", "express"],
        "Databases": ["sql", "mongodb"],
        "Testing & Deployment": ["testing", "deployment", "docker"],
        "APIs": ["rest api", "graphql"],
    },
    "ui/ux designer": {
        "Research": ["ux research", "user research"],
        "Design": ["wireframing", "prototyping", "figma", "adobe xd"],
        "Systems": ["design systems"],
        "Usability": ["usability testing"],
        "Tools": ["figma", "sketch"],
    },
    "business analyst": {
        "Requirements": ["requirements gathering", "documentation"],
        "Data": ["sql", "data analysis", "excel"],
        "Communication": ["communication", "stakeholder management"],
        "Process": ["process analysis", "business intelligence"],
        "Tools": ["power bi", "tableau", "jira"],
    },
}

GENERIC_CATEGORIES = {
    "Core Technical Skills": [],
    "Tools & Platforms": [],
    "Domain Knowledge": [],
    "Projects & Practice": ["projects"],
    "Soft/Process Skills": ["communication", "teamwork", "documentation"],
}

READINESS_SCORE_PATTERN = re.compile(
    r"Readiness Score\**:?\**\s*(\d{1,3})\s*/\s*100", re.IGNORECASE
)


def _normalize(skill: str) -> str:
    return str(skill or "").strip().lower()


def get_role_taxonomy(job_role: str) -> dict:
    """Return the category->expected-skills map for a role, falling back
    to a generic taxonomy for roles not in ROLE_SKILL_MAP."""
    key = _normalize(job_role)
    for role_key, taxonomy in ROLE_SKILL_MAP.items():
        if role_key in key or key in role_key:
            return taxonomy
    return GENERIC_CATEGORIES


def compute_category_scores(skills, job_role: str) -> dict:
    """
    Returns {category_name: score_0_to_100} for the given skills
    against the target role's taxonomy.

    A category with no defined expected skills (generic fallback)
    scores on presence-of-any-relevant-keyword as a rough signal,
    capped so it can't dominate the chart.
    """
    student_skills = {_normalize(s) for s in (skills or []) if _normalize(s)}
    taxonomy = get_role_taxonomy(job_role)

    scores = {}
    for category, expected in taxonomy.items():
        if not expected:
            # Generic bucket with no fixed list: reward having *any*
            # skills at all, capped at a modest baseline so it doesn't
            # misrepresent real category coverage.
            scores[category] = 40 if student_skills else 10
            continue

        matched = sum(
            1 for exp in expected
            if any(exp in s or s in exp for s in student_skills)
        )
        scores[category] = round(min(100, (matched / len(expected)) * 100))

    return scores


def compute_overall_score(category_scores: dict) -> int:
    if not category_scores:
        return 0
    return round(sum(category_scores.values()) / len(category_scores))


def extract_readiness_score(decision_text: str, fallback: int = None) -> int:
    """Pull 'Readiness Score: XX/100' out of the decision_agent's
    narrative output. Falls back to a computed score if parsing fails,
    so the gauge always has a number to show."""
    if decision_text:
        match = READINESS_SCORE_PATTERN.search(decision_text)
        if match:
            return max(0, min(100, int(match.group(1))))
    return fallback if fallback is not None else 0
