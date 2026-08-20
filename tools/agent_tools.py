"""
Consolidated LangGraph Tools wrapping the underlying CoordinationEngine.
This fulfills your mentor's requirement to condense the navigation/agents 
into ~3 broader AI tools used by the central assistant.
"""

from typing import Optional
from langchain_core.tools import tool
from coordination_engine import CoordinationEngine
from utils.student_store import get_student_profile, load_student_profile
from tools.company_rag import semantic_search_companies

# Initialize the tested CoordinationEngine instance
engine = CoordinationEngine()

def _get_student_context(username: str = "default_user") -> dict:
    """Helper to retrieve persisted student profile or default fallback parameters."""
    profile = load_student_profile(username)
    
    # Fallback to default_user or first available profile if username isn't found
    if not profile or not profile.get("skills"):
        profile = load_student_profile("default_user") or {}
        
    return {
        "name": profile.get("name", "Student"),
        "branch": profile.get("branch", "Computer Science"),
        "year": profile.get("year", "3rd Year"),
        "cgpa": profile.get("cgpa", 8.0),
        "skills": profile.get("skills", ["Python", "Java", "SQL"]),
        "job_role": profile.get("target_role", profile.get("job_role", "Software Engineer")),
        "projects": profile.get("projects", "Not provided"),
        "experience": profile.get("experience", "Not provided"),
        "certifications": profile.get("certifications", "Not provided")
    }

@tool
def evaluate_profile_and_skill_gap(username: str = "default_user", user_question: str = "") -> str:
    """
    Analyzes the student's profile and compares their current technical/professional 
    skills against the expectations for their target role to identify missing skills and gaps.
    """
    context = _get_student_context(username)
    results = engine.run(
        name=context["name"],
        branch=context["branch"],
        year=context["year"],
        cgpa=context["cgpa"],
        skills=context["skills"],
        job_role=context["job_role"],
        question=user_question or "Skill gap analysis",
        request_type="skill",
        projects=context["projects"],
        experience=context["experience"],
        certifications=context["certifications"]
    )
    
    output = []
    if results.get("skill_gap"):
        output.append(f"### Skill Gap Analysis for {context['job_role']}\n{results['skill_gap']}")
    return "\n\n".join(output) if output else "Could not generate skill gap analysis."

@tool
def match_companies_and_placement_readiness(username: str = "default_user", user_question: str = "") -> str:
    """
    Retrieves the candidate's profile, searches open job datasets, matches company requirements, 
    and returns matching companies with evidence and placement readiness analysis.
    """
    context = _get_student_context(username)
    
    # 1. Run Company Analysis
    company_results = engine.run(
        name=context["name"],
        branch=context["branch"],
        year=context["year"],
        cgpa=context["cgpa"],
        skills=context["skills"],
        job_role=context["job_role"],
        question=user_question or "Match companies for my profile",
        request_type="company",
        projects=context["projects"],
        experience=context["experience"],
        certifications=context["certifications"]
    )
    
    # 2. Run Placement Readiness Analysis
    placement_results = engine.run(
        name=context["name"],
        branch=context["branch"],
        year=context["year"],
        cgpa=context["cgpa"],
        skills=context["skills"],
        job_role=context["job_role"],
        question=user_question or "Placement readiness",
        request_type="placement",
        projects=context["projects"],
        experience=context["experience"],
        certifications=context["certifications"]
    )
    
    response_blocks = []
    
    # Jobs & Company Matches
    if company_results.get("jobs"):
        job_summary = "\n".join([
            f"- **{j.get('title')}** at **{j.get('company')}** (Match Score: {j.get('match_score', 'N/A')}%)"
            for j in company_results["jobs"][:5]
        ])
        response_blocks.append(f"### Recommended Openings & Matches\n{job_summary}")
        
    if company_results.get("companies"):
        response_blocks.append(f"### Matching Rationale & Evidence\n{company_results['companies']}")
        
    # Placement Verdict
    if placement_results.get("decision"):
        response_blocks.append(f"### Placement Readiness Verdict\n{placement_results['decision']}")
        
    return "\n\n".join(response_blocks) if response_blocks else "No matching company details found."

@tool
def generate_learning_roadmap_and_interview_prep(username: str = "default_user", user_question: str = "") -> str:
    """
    Generates a personalized learning roadmap to bridge identified skill gaps 
    and produces role-specific technical and HR interview preparation questions.
    """
    context = _get_student_context(username)
    
    learning_res = engine.run(
        name=context["name"],
        branch=context["branch"],
        year=context["year"],
        cgpa=context["cgpa"],
        skills=context["skills"],
        job_role=context["job_role"],
        question=user_question or "Learning roadmap",
        request_type="learning"
    )
    
    interview_res = engine.run(
        name=context["name"],
        branch=context["branch"],
        year=context["year"],
        cgpa=context["cgpa"],
        skills=context["skills"],
        job_role=context["job_role"],
        question=user_question or "Interview preparation",
        request_type="interview"
    )
    
    parts = []
    if learning_res.get("roadmap"):
        parts.append(f"### Personalized Learning Roadmap\n{learning_res['roadmap']}")
    if interview_res.get("interview"):
        parts.append(f"### Interview Preparation Guide\n{interview_res['interview']}")
        
    return "\n\n".join(parts) if parts else "Could not generate roadmap and interview preparation."


@tool
def query_company_intelligence(user_question: str, username: str = "default_user") -> str:
    """
    Answers free-form questions about specific companies' hiring criteria,
    CTC ranges, interview rounds, and commonly tested topics using semantic
    search over the company recruitment dataset. Use this for questions like
    "What DSA topics does Amazon ask for 8+ CGPA CSE graduates?" or
    "What's the interview process at Google?" rather than the general
    company-matching tool, which only checks the student's own profile
    against job requirements.
    """
    if not user_question or not user_question.strip():
        return "Please ask a specific question about a company's hiring criteria."

    matches = semantic_search_companies(user_question, n_results=5)

    if not matches:
        return (
            "No matching company criteria found in the dataset for that query. "
            "Try naming a specific company or role."
        )

    blocks = []
    for match in matches:
        meta = match["metadata"]
        blocks.append(
            f"**{meta.get('company', 'Unknown')} — {meta.get('role', '')}**\n"
            f"{match['document']}"
        )

    return "\n\n".join(blocks)