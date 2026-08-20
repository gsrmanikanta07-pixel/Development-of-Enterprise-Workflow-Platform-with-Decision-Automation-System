# ============================================================
# JOB SEARCH TOOL
# ============================================================

import re


class JobSearchTool:
    """
    Controlled local job dataset for the Placement Portal.

    IMPORTANT:
    - This is project/demo job data.
    - It does NOT represent live vacancies.
    - It does NOT claim that these companies are currently hiring.
    - The data is used only for profile-to-job matching.
    """

    def __init__(self):

        self.jobs = [

            # ==================================================
            # DATA ANALYST
            # ==================================================

            {
                "company": "TCS",
                "job_title": "Data Analyst",
                "role": "Data Analyst",
                "skills": [
                    "Python",
                    "SQL",
                    "Excel",
                    "Power BI",
                    "Data Analysis",
                ],
                "min_cgpa": 6.0,
                "location": "India",
                "job_type": "Entry Level",
                "hiring_status": "Available in project dataset",
            },

            {
                "company": "Infosys",
                "job_title": "Data Analyst",
                "role": "Data Analyst",
                "skills": [
                    "Python",
                    "SQL",
                    "Excel",
                    "Power BI",
                    "Data Visualization",
                ],
                "min_cgpa": 6.0,
                "location": "India",
                "job_type": "Entry Level",
                "hiring_status": "Available in project dataset",
            },

            {
                "company": "Accenture",
                "job_title": "Data Analyst",
                "role": "Data Analyst",
                "skills": [
                    "Python",
                    "SQL",
                    "Excel",
                    "Power BI",
                    "Data Analysis",
                ],
                "min_cgpa": 6.5,
                "location": "India",
                "job_type": "Entry Level",
                "hiring_status": "Available in project dataset",
            },

            {
                "company": "Wipro",
                "job_title": "Junior Data Analyst",
                "role": "Data Analyst",
                "skills": [
                    "Python",
                    "SQL",
                    "Excel",
                    "Data Visualization",
                ],
                "min_cgpa": 6.0,
                "location": "India",
                "job_type": "Entry Level",
                "hiring_status": "Available in project dataset",
            },

            {
                "company": "Cognizant",
                "job_title": "Data Analyst",
                "role": "Data Analyst",
                "skills": [
                    "Python",
                    "SQL",
                    "Excel",
                    "Power BI",
                    "Data Analysis",
                ],
                "min_cgpa": 6.0,
                "location": "India",
                "job_type": "Entry Level",
                "hiring_status": "Available in project dataset",
            },

            {
                "company": "Capgemini",
                "job_title": "Data Analyst",
                "role": "Data Analyst",
                "skills": [
                    "Python",
                    "SQL",
                    "Excel",
                    "Power BI",
                ],
                "min_cgpa": 6.0,
                "location": "India",
                "job_type": "Entry Level",
                "hiring_status": "Available in project dataset",
            },

            {
                "company": "Deloitte",
                "job_title": "Data Analyst",
                "role": "Data Analyst",
                "skills": [
                    "Python",
                    "SQL",
                    "Excel",
                    "Power BI",
                    "Data Visualization",
                ],
                "min_cgpa": 7.0,
                "location": "India",
                "job_type": "Entry Level",
                "hiring_status": "Available in project dataset",
            },

            {
                "company": "IBM",
                "job_title": "Junior Data Analyst",
                "role": "Data Analyst",
                "skills": [
                    "Python",
                    "SQL",
                    "Excel",
                    "Data Analysis",
                    "Statistics",
                ],
                "min_cgpa": 6.5,
                "location": "India",
                "job_type": "Entry Level",
                "hiring_status": "Available in project dataset",
            },

            # ==================================================
            # BUSINESS ANALYST
            # ==================================================

            {
                "company": "Accenture",
                "job_title": "Business Analyst",
                "role": "Business Analyst",
                "skills": [
                    "SQL",
                    "Excel",
                    "Power BI",
                    "Business Analysis",
                    "Communication",
                ],
                "min_cgpa": 6.0,
                "location": "India",
                "job_type": "Entry Level",
                "hiring_status": "Available in project dataset",
            },

            {
                "company": "Deloitte",
                "job_title": "Business Analyst",
                "role": "Business Analyst",
                "skills": [
                    "SQL",
                    "Excel",
                    "Power BI",
                    "Business Analysis",
                ],
                "min_cgpa": 7.0,
                "location": "India",
                "job_type": "Entry Level",
                "hiring_status": "Available in project dataset",
            },

            {
                "company": "Infosys",
                "job_title": "Business Analyst",
                "role": "Business Analyst",
                "skills": [
                    "SQL",
                    "Excel",
                    "Data Analysis",
                    "Communication",
                ],
                "min_cgpa": 6.0,
                "location": "India",
                "job_type": "Entry Level",
                "hiring_status": "Available in project dataset",
            },

            # ==================================================
            # DATA SCIENCE
            # ==================================================

            {
                "company": "IBM",
                "job_title": "Data Science Intern",
                "role": "Data Scientist",
                "skills": [
                    "Python",
                    "SQL",
                    "Statistics",
                    "Machine Learning",
                    "Pandas",
                    "NumPy",
                ],
                "min_cgpa": 7.0,
                "location": "India",
                "job_type": "Internship",
                "hiring_status": "Available in project dataset",
            },

            {
                "company": "TCS",
                "job_title": "Junior Data Scientist",
                "role": "Data Scientist",
                "skills": [
                    "Python",
                    "SQL",
                    "Statistics",
                    "Machine Learning",
                    "Pandas",
                ],
                "min_cgpa": 6.5,
                "location": "India",
                "job_type": "Entry Level",
                "hiring_status": "Available in project dataset",
            },

            # ==================================================
            # AI / ML
            # ==================================================

            {
                "company": "Infosys",
                "job_title": "AI/ML Engineer",
                "role": "AI/ML Engineer",
                "skills": [
                    "Python",
                    "Machine Learning",
                    "Deep Learning",
                    "SQL",
                    "TensorFlow",
                ],
                "min_cgpa": 6.5,
                "location": "India",
                "job_type": "Entry Level",
                "hiring_status": "Available in project dataset",
            },

            {
                "company": "Wipro",
                "job_title": "Machine Learning Engineer",
                "role": "AI/ML Engineer",
                "skills": [
                    "Python",
                    "Machine Learning",
                    "Deep Learning",
                    "SQL",
                ],
                "min_cgpa": 6.0,
                "location": "India",
                "job_type": "Entry Level",
                "hiring_status": "Available in project dataset",
            },

            # ==================================================
            # SOFTWARE ENGINEER
            # ==================================================

            {
                "company": "TCS",
                "job_title": "Software Engineer",
                "role": "Software Engineer",
                "skills": [
                    "Python",
                    "Java",
                    "SQL",
                    "Data Structures",
                    "Algorithms",
                    "Git",
                ],
                "min_cgpa": 6.0,
                "location": "India",
                "job_type": "Entry Level",
                "hiring_status": "Available in project dataset",
            },

            {
                "company": "Infosys",
                "job_title": "Software Engineer",
                "role": "Software Engineer",
                "skills": [
                    "Python",
                    "Java",
                    "SQL",
                    "Data Structures",
                    "Algorithms",
                ],
                "min_cgpa": 6.0,
                "location": "India",
                "job_type": "Entry Level",
                "hiring_status": "Available in project dataset",
            },

            {
                "company": "Wipro",
                "job_title": "Software Developer",
                "role": "Software Engineer",
                "skills": [
                    "Python",
                    "Java",
                    "SQL",
                    "Git",
                    "Data Structures",
                ],
                "min_cgpa": 6.0,
                "location": "India",
                "job_type": "Entry Level",
                "hiring_status": "Available in project dataset",
            },

            # ==================================================
            # CYBERSECURITY
            # ==================================================

            {
                "company": "TCS",
                "job_title": "Cybersecurity Analyst",
                "role": "Cybersecurity Analyst",
                "skills": [
                    "Cybersecurity",
                    "Networking",
                    "Linux",
                    "Python",
                    "SIEM",
                ],
                "min_cgpa": 6.0,
                "location": "India",
                "job_type": "Entry Level",
                "hiring_status": "Available in project dataset",
            },

            {
                "company": "Deloitte",
                "job_title": "Cybersecurity Analyst",
                "role": "Cybersecurity Analyst",
                "skills": [
                    "Cybersecurity",
                    "Networking",
                    "Linux",
                    "SIEM",
                    "Risk Analysis",
                ],
                "min_cgpa": 7.0,
                "location": "India",
                "job_type": "Entry Level",
                "hiring_status": "Available in project dataset",
            },

            # ==================================================
            # CLOUD
            # ==================================================

            {
                "company": "Accenture",
                "job_title": "Cloud Engineer",
                "role": "Cloud Engineer",
                "skills": [
                    "AWS",
                    "Azure",
                    "Python",
                    "Linux",
                    "Networking",
                ],
                "min_cgpa": 6.0,
                "location": "India",
                "job_type": "Entry Level",
                "hiring_status": "Available in project dataset",
            },

            {
                "company": "Capgemini",
                "job_title": "Cloud Engineer",
                "role": "Cloud Engineer",
                "skills": [
                    "AWS",
                    "Azure",
                    "Linux",
                    "Python",
                    "Networking",
                ],
                "min_cgpa": 6.0,
                "location": "India",
                "job_type": "Entry Level",
                "hiring_status": "Available in project dataset",
            },

            # ==================================================
            # WEB DEVELOPMENT
            # ==================================================

            {
                "company": "Cognizant",
                "job_title": "Web Developer",
                "role": "Web Developer",
                "skills": [
                    "HTML",
                    "CSS",
                    "JavaScript",
                    "React",
                    "SQL",
                ],
                "min_cgpa": 6.0,
                "location": "India",
                "job_type": "Entry Level",
                "hiring_status": "Available in project dataset",
            },

            {
                "company": "Wipro",
                "job_title": "Frontend Developer",
                "role": "Web Developer",
                "skills": [
                    "HTML",
                    "CSS",
                    "JavaScript",
                    "React",
                ],
                "min_cgpa": 6.0,
                "location": "India",
                "job_type": "Entry Level",
                "hiring_status": "Available in project dataset",
            },
        ]

    # ============================================================
    # TEXT NORMALIZATION
    # ============================================================

    def normalize(self, value):

        if value is None:
            return ""

        value = str(value).lower().strip()

        value = re.sub(
            r"[^a-z0-9+#./ -]",
            " ",
            value,
        )

        value = re.sub(
            r"\s+",
            " ",
            value,
        )

        return value.strip()

    # ============================================================
    # SKILL NORMALIZATION
    # ============================================================

    def normalize_skills(self, skills):

        if skills is None:
            return []

        if isinstance(skills, str):

            cleaned = skills.strip()

            # Handle strings such as:
            # ["Python", "SQL"]
            cleaned = cleaned.strip("[]")

            parts = re.split(
                r",|;|\||\n",
                cleaned,
            )

        elif isinstance(
            skills,
            (list, tuple, set),
        ):

            parts = skills

        else:

            parts = [skills]

        result = []

        for skill in parts:

            skill = str(skill).strip()

            skill = skill.strip("\"'")

            if skill:
                result.append(skill)

        return result

    # ============================================================
    # ROLE NORMALIZATION
    # ============================================================

    def normalize_role(self, role):

        role = self.normalize(role)

        aliases = {

            "data analyst intern":
                "data analyst",

            "junior data analyst":
                "data analyst",

            "data analytics":
                "data analyst",

            "data analytics intern":
                "data analyst",

            "business intelligence analyst":
                "data analyst",

            "bi analyst":
                "data analyst",

            "data scientist intern":
                "data scientist",

            "ml engineer":
                "ai/ml engineer",

            "machine learning engineer":
                "ai/ml engineer",

            "ai engineer":
                "ai/ml engineer",

            "software developer":
                "software engineer",

            "software development engineer":
                "software engineer",

            "cyber security analyst":
                "cybersecurity analyst",

            "cyber security":
                "cybersecurity analyst",

            "security analyst":
                "cybersecurity analyst",

            "frontend developer":
                "web developer",

            "full stack developer":
                "web developer",
        }

        return aliases.get(
            role,
            role,
        )

    # ============================================================
    # ROLE MATCHING
    # ============================================================

    def role_matches(
        self,
        requested_role,
        job_role,
    ):

        requested = self.normalize_role(
            requested_role,
        )

        available = self.normalize_role(
            job_role,
        )

        if not requested or not available:
            return False

        if requested == available:
            return True

        if (
            requested in available
            or available in requested
        ):
            return True

        role_groups = [

            {
                "data analyst",
                "business analyst",
                "bi analyst",
            },

            {
                "data scientist",
                "ai/ml engineer",
            },

            {
                "software engineer",
                "web developer",
            },
        ]

        for group in role_groups:

            if (
                requested in group
                and available in group
            ):
                return True

        return False

    # ============================================================
    # SKILL MATCHING
    # ============================================================

    def skill_matches(
        self,
        student_skill,
        required_skill,
    ):

        student = self.normalize(
            student_skill,
        )

        required = self.normalize(
            required_skill,
        )

        if not student or not required:
            return False

        if student == required:
            return True

        # Handle common variations.

        if (
            student in required
            or required in student
        ):
            return True

        return False

    # ============================================================
    # SEARCH JOBS
    # ============================================================

    def search(
        self,
        skills=None,
        role=None,
    ):

        requested_skills = self.normalize_skills(
            skills,
        )

        requested_role = (
            str(role).strip()
            if role is not None
            else ""
        )

        print(
            "\n========== JOB SEARCH TOOL =========="
        )

        print(
            "Requested Role:",
            requested_role,
        )

        print(
            "Student Skills:",
            requested_skills,
        )

        print(
            "Total Available Jobs:",
            len(self.jobs),
        )

        results = []

        # ========================================================
        # ROLE FILTER
        # ========================================================

        for job in self.jobs:

            job_role = job.get(
                "role",
                "",
            )

            if not self.role_matches(
                requested_role,
                job_role,
            ):
                continue

            required_skills = job.get(
                "skills",
                [],
            )

            # ====================================================
            # MATCH STUDENT SKILLS
            # ====================================================

            matching_skills = []

            for student_skill in requested_skills:

                for required_skill in required_skills:

                    if self.skill_matches(
                        student_skill,
                        required_skill,
                    ):

                        matching_skills.append(
                            required_skill
                        )

                        break

            # Remove duplicates while
            # preserving order.

            matching_skills = list(
                dict.fromkeys(
                    matching_skills
                )
            )

            # ====================================================
            # FIND MISSING SKILLS
            # ====================================================

            missing_skills = []

            for required_skill in required_skills:

                if not any(
                    self.skill_matches(
                        student_skill,
                        required_skill,
                    )
                    for student_skill in requested_skills
                ):

                    missing_skills.append(
                        required_skill
                    )

            # ====================================================
            # MATCH PERCENTAGE
            # ====================================================

            total_required = len(
                required_skills
            )

            if total_required > 0:

                match_percentage = round(
                    (
                        len(matching_skills)
                        / total_required
                    )
                    * 100
                )

            else:

                match_percentage = 0

            # ====================================================
            # CREATE RESULT
            # ====================================================

            result = dict(job)

            result["matching_skills"] = (
                matching_skills
            )

            result["missing_skills"] = (
                missing_skills
            )

            result["skill_match_percentage"] = (
                match_percentage
            )

            results.append(
                result
            )

        # ========================================================
        # SORT BEST MATCH FIRST
        # ========================================================

        results.sort(
            key=lambda job: (
                job.get(
                    "skill_match_percentage",
                    0,
                ),
                len(
                    job.get(
                        "matching_skills",
                        [],
                    )
                ),
            ),
            reverse=True,
        )

        print(
            "Matching Jobs Found:",
            len(results),
        )

        for job in results:

            print(
                "-",
                job.get("company"),
                "|",
                job.get("job_title"),
                "|",
                job.get(
                    "skill_match_percentage",
                    0,
                ),
                "%",
                "| Matching:",
                job.get(
                    "matching_skills",
                    [],
                ),
                "| Missing:",
                job.get(
                    "missing_skills",
                    [],
                ),
            )

        print(
            "=====================================\n"
        )

        return results

    # ============================================================
    # GET ALL JOBS
    # ============================================================

    def get_all_jobs(self):

        return list(
            self.jobs
        )
