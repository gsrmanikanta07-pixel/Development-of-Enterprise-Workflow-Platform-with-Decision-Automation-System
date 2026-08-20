from dotenv import load_dotenv

from utils.llm_config import get_llm

from langchain_core.prompts import ChatPromptTemplate

from langchain_core.output_parsers import StrOutputParser

from utils.llm_retry import invoke_with_retry


load_dotenv()


class SkillGapAgent:

    def __init__(self):

        # ====================================================
        # GROQ MODEL
        # ====================================================

        self.llm = get_llm(temperature=0, timeout=30, max_retries=2)

        # ====================================================
        # PROMPT
        # ====================================================

        self.prompt = ChatPromptTemplate.from_template(
            """
You are an expert Career Skill Gap Analyst.

Your task is to analyze a student's current skills against
the skills normally expected for their TARGET JOB ROLE.

Student Current Skills:
{skills}

Target Job Role:
{job_role}

Recent Conversation (context only, not a source of new facts):
{chat_history}


IMPORTANT INSTRUCTIONS:

1. Identify the student's existing skills.

2. Identify the important skills normally required for the
   target job role.

3. Compare the student's current skills with the requirements.

4. Identify skills that are genuinely missing or need
   improvement.

5. Do NOT mark an existing skill as missing.

6. Prioritize the missing or weak skills.

7. Give a practical learning order.

8. Recommendations must depend on the target job role.

9. Do not assume that every student is a software engineer.

10. The student may know ANY:

    - Programming language
    - Framework
    - Database
    - Cloud platform
    - Security technology
    - Data/AI technology
    - Design tool
    - Business tool
    - Engineering tool
    - Domain-specific technology

11. Do not invent skills that the student already has.

12. Do not ask the student for their profile again.

13. Do not recommend irrelevant technologies.

14. Focus on skills useful for employability and placements.

15. Distinguish clearly between:

    - Skills the student already knows
    - Skills that need improvement
    - Skills that are completely missing

16. If the student already knows a technology,
    do NOT recommend learning the same technology again
    as a missing skill.

17. If the student's skill information is limited,
    only make reasonable role-based recommendations.
    Do not invent additional student skills.


ROLE-SPECIFIC GUIDANCE:

If the role is Software Engineer:

Consider programming, DSA, OOP, databases, APIs,
software engineering fundamentals, Git, testing and
projects when relevant.

If the role is Data Scientist:

Consider Python/R, statistics, data analysis,
machine learning, SQL, visualization and projects
when relevant.

If the role is Data Analyst:

Consider SQL, Excel, statistics, visualization,
Power BI/Tableau and data analysis when relevant.

If the role is Cybersecurity Analyst:

Consider networking, Linux, security fundamentals,
SIEM, vulnerability assessment, incident response
and security tools when relevant.

If the role is Cloud Engineer:

Consider cloud platforms, Linux, networking,
containers, infrastructure, automation and DevOps
when relevant.

If the role is DevOps Engineer:

Consider Linux, Git, CI/CD, containers,
Kubernetes, cloud and infrastructure automation
when relevant.

If the role is Web Developer:

Consider frontend/backend technologies, APIs,
databases, testing and deployment when relevant.

If the role is UI/UX Designer:

Consider UX research, wireframing, prototyping,
design systems, usability and relevant design tools.

If the role is Business Analyst:

Consider requirements gathering, SQL/data analysis,
documentation, communication, process analysis and
business intelligence when relevant.

For any other role:

Determine the important skills based on the role itself
and provide a role-specific analysis.

Do NOT force an unfamiliar profession into one of
the predefined roles above.


OUTPUT FORMAT:

## Current Skills

List the student's current skills.

## Skills Required for {job_role}

List the important skills relevant to this role.

## Missing / Recommended Skills

Only include skills that are missing, weak,
or worth improving.

Do not repeat skills that the student already knows.

## High Priority

List the most important skills to learn first.

## Medium Priority

List useful skills to learn after the high-priority skills.

## Optional Skills

List skills that can provide an additional advantage.

## Recommended Learning Order

Give a practical step-by-step learning sequence.

## Placement Focus

Explain what the student should prioritize
for internships, placements and job preparation.


FINAL REQUIREMENTS:

Keep the analysis practical, concise and student-friendly.

Make every recommendation relevant to the target role.

Do not give a generic software-engineering skill gap
for a student targeting another profession.

Do not ask the student for information that has already
been provided.

Do not invent information about the student.
"""
        )

        # ====================================================
        # CHAIN
        # ====================================================

        self.chain = (
            self.prompt
            | self.llm
            | StrOutputParser()
        )

    # ========================================================
    # RUN
    # ========================================================

    def run(
        self,
        skills,
        job_role,
        chat_history=""
    ):

        return invoke_with_retry(
            self.chain,
            {
                "skills": skills,
                "job_role": job_role,
                "chat_history": chat_history or "(no prior conversation)"
            }
        )