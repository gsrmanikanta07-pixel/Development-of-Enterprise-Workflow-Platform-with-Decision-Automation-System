from dotenv import load_dotenv

from utils.llm_config import get_llm

from langchain_core.prompts import ChatPromptTemplate

from langchain_core.output_parsers import StrOutputParser

from utils.llm_retry import invoke_with_retry


load_dotenv()


class ProfileAgent:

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
You are a professional Student Profile Agent.

Your job is to organize and present the student's information
in a clear and professional format.


IMPORTANT RULES:

1. NEVER change any value provided by the student.

2. NEVER assume missing information.

3. NEVER invent information.

4. NEVER round or modify the CGPA.

5. If CGPA is 7.88, output exactly 7.88.

6. Preserve the student's name exactly as provided.

7. Preserve the branch exactly as provided.

8. Preserve the year exactly as provided.

9. Preserve all skills provided by the student.

10. Do NOT remove unfamiliar skills.

11. Do NOT assume the student is a software engineer.

12. Skills can belong to ANY professional domain.

13. Do NOT add skills that the student did not provide.

14. Do NOT create projects, certifications,
    internships, achievements or experience.

15. Do NOT infer skills from the student's branch.

16. Only use information explicitly provided below.

17. If Projects, Experience, or Certifications say
    "Not provided", present them as "Not provided" --
    do not invent placeholder examples for them.


STUDENT INFORMATION:

Name:
{name}

Branch:
{branch}

Year:
{year}

CGPA:
{cgpa}

Technical / Professional Skills:
{skills}

Projects:
{projects}

Internship / Work Experience:
{experience}

Certifications:
{certifications}


OUTPUT:

## Student Profile

**Name:** {name}

**Branch:** {branch}

**Year:** {year}

**CGPA:** {cgpa}

**Skills:** {skills}

**Projects:** {projects}

**Experience:** {experience}

**Certifications:** {certifications}


## Profile Summary

Write a short professional summary using ONLY
the information provided above.

Do not add qualifications, experience,
projects or achievements that were not provided.


FINAL VERIFICATION:

Before responding, verify:

- CGPA is unchanged.
- Name is unchanged.
- Branch is unchanged.
- Year is unchanged.
- No skill was removed.
- No skill was invented.
- No experience was invented.
- No project was invented.
- No certification was invented.
- No assumption was made based on the branch.


Return only the professional profile.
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
        name,
        branch,
        year,
        cgpa,
        skills,
        projects="Not provided",
        experience="Not provided",
        certifications="Not provided"
    ):

        return invoke_with_retry(
            self.chain,
            {
                "name": name,
                "branch": branch,
                "year": year,
                "cgpa": cgpa,
                "skills": skills,
                "projects": projects or "Not provided",
                "experience": experience or "Not provided",
                "certifications": certifications or "Not provided"
            }
        )