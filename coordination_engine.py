# ============================================================
# COORDINATION ENGINE
# ============================================================

from agents.profile_agent.profile_agent import ProfileAgent
from agents.skill_gap_agent.skill_gap_agent import SkillGapAgent
from agents.company_agent.company_agent import CompanyAgent
from agents.learning_agent.learning_agent import LearningAgent
from agents.interview_agent.interview_agent import InterviewAgent
from agents.decision_agent.decision_agent import DecisionAgent

from tools.job_search_tool import JobSearchTool
from history.history_manager import add_history

# ------------------------------------------------------------
# Shared intent classifier (single source of truth).
# ui/streamlit_app.py uses the SAME function, so the UI layer
# and the engine can never disagree about what request_type a
# question maps to.
# ------------------------------------------------------------
from utils.chat_state import classify_question


DEFAULT_CHAT_HISTORY = "No previous conversation in this session."


class CoordinationEngine:

    # ========================================================
    # INITIALIZATION
    # ========================================================

    def __init__(self):

        print(
            "\nInitializing Coordination Engine..."
        )

        self.profile_agent = ProfileAgent()

        self.skill_gap_agent = SkillGapAgent()

        self.company_agent = CompanyAgent()

        self.learning_agent = LearningAgent()

        self.interview_agent = InterviewAgent()

        self.decision_agent = DecisionAgent()

        self.job_search_tool = JobSearchTool()

        print(
            "Coordination Engine initialized."
        )

    # ========================================================
    # NORMALIZE SKILLS
    # ========================================================

    def normalize_skills(self, skills):

        if skills is None:
            return []

        # --------------------------------------------
        # Already a list
        # --------------------------------------------

        if isinstance(
            skills,
            (list, tuple, set)
        ):

            return [
                str(skill).strip()
                for skill in skills
                if str(skill).strip()
            ]

        # --------------------------------------------
        # String
        # --------------------------------------------

        if isinstance(
            skills,
            str
        ):

            skills = skills.strip()

            if not skills:
                return []

            # Support comma-separated skills

            if "," in skills:

                return [
                    skill.strip()
                    for skill in skills.split(",")
                    if skill.strip()
                ]

            # Support semicolon-separated

            if ";" in skills:

                return [
                    skill.strip()
                    for skill in skills.split(";")
                    if skill.strip()
                ]

            # Support pipe-separated

            if "|" in skills:

                return [
                    skill.strip()
                    for skill in skills.split("|")
                    if skill.strip()
                ]

            # Single skill

            return [skills]

        return [str(skills).strip()]

    # ========================================================
    # DETECT REQUEST TYPE
    #
    # Thin wrapper around the shared classifier, kept only so
    # any existing external callers of
    # engine.detect_request_type(...) keep working. New code
    # should prefer utils.chat_state.classify_question directly,
    # or better yet pass request_type into run() explicitly.
    # ========================================================

    def detect_request_type(
        self,
        question
    ):

        return classify_question(question)

    # ========================================================
    # SAFE DISPLAY VALUE
    #
    # ChatPromptTemplate does plain string substitution, so
    # passing Python None straight into .invoke({...}) renders
    # as the literal text "None" inside the prompt sent to the
    # LLM. The agents' own prompts instruct them to write
    # "Not provided" for missing info, so missing upstream
    # results should look the same way to the LLM, not like a
    # real value called "None". Also collapses an empty
    # list/dict to the same placeholder for the same reason.
    # ========================================================

    def _safe(self, value, placeholder="Not provided"):

        if value is None:

            return placeholder

        if isinstance(value, (list, dict)) and len(value) == 0:

            return placeholder

        return value

    # ========================================================
    # SEARCH JOBS
    # ========================================================

    def search_jobs(
        self,
        job_role,
        skills
    ):

        if not job_role:

            print(
                "Job search skipped: no target role."
            )

            return []

        try:

            normalized_skills = (
                self.normalize_skills(
                    skills
                )
            )

            print(
                "\n========== ENGINE JOB SEARCH =========="
            )

            print(
                "Role:",
                job_role
            )

            print(
                "Skills:",
                normalized_skills
            )

            jobs = self.job_search_tool.search(

                skills=normalized_skills,

                role=job_role
            )

            print(
                "Jobs returned:",
                len(jobs or [])
            )

            print(
                "========================================\n"
            )

            return jobs or []

        except Exception as error:

            print(
                "Job search error:",
                error
            )

            return []

    # ========================================================
    # SAVE HISTORY
    # ========================================================

    def save_execution_history(
        self,
        request_type,
        name,
        job_role,
        results
    ):

        try:

            add_history(

                action=(
                    f"Career analysis: "
                    f"{request_type}"
                ),

                username=(
                    name
                    or
                    "anonymous"
                ),

                details={

                    "request_type":
                        request_type,

                    "job_role":
                        job_role or "",

                    "has_profile":
                        results.get(
                            "profile"
                        ) is not None,

                    "has_skill_gap":
                        results.get(
                            "skill_gap"
                        ) is not None,

                    "job_count":
                        len(
                            results.get(
                                "jobs",
                                []
                            )
                        ),

                    "has_companies":
                        results.get(
                            "companies"
                        ) is not None,

                    "has_roadmap":
                        results.get(
                            "roadmap"
                        ) is not None,

                    "has_interview":
                        results.get(
                            "interview"
                        ) is not None,

                    "has_decision":
                        results.get(
                            "decision"
                        ) is not None
                }
            )

        except Exception as error:

            print(
                "History save error:",
                error
            )

    # ========================================================
    # RUN ENGINE
    # ========================================================

    def run(
        self,
        name,
        branch,
        year,
        cgpa,
        skills,
        job_role,
        question="",
        request_type=None,
        chat_history=DEFAULT_CHAT_HISTORY,
        projects="Not provided",
        experience="Not provided",
        certifications="Not provided"
    ):

        # ====================================================
        # NORMALIZE INPUTS
        # ====================================================

        skills = self.normalize_skills(
            skills
        )

        job_role = (
            str(job_role).strip()
            if job_role
            else ""
        )

        chat_history = chat_history or DEFAULT_CHAT_HISTORY

        projects = projects or "Not provided"
        experience = experience or "Not provided"
        certifications = certifications or "Not provided"

        # ----------------------------------------------------
        # IMPORTANT: prefer the request_type passed in by the
        # caller (e.g. ui/streamlit_app.py, which already
        # classified the question for UI routing). Only fall
        # back to guessing from the raw question text if the
        # caller didn't supply one. This is what keeps the UI's
        # routing and the engine's routing in sync.
        # ----------------------------------------------------

        if request_type:

            request_type = str(request_type).strip().lower()

        else:

            request_type = classify_question(question)

        # ====================================================
        # DEBUG
        # ====================================================

        print(
            "\n========================================"
        )

        print(
            "       COORDINATION ENGINE"
        )

        print(
            "========================================"
        )

        print(
            "Question:",
            question
        )

        print(
            "Request Type (used):",
            request_type
        )

        print(
            "Name:",
            name
        )

        print(
            "Branch:",
            branch
        )

        print(
            "Year:",
            year
        )

        print(
            "CGPA:",
            cgpa
        )

        print(
            "Skills:",
            skills
        )

        print(
            "Target Role:",
            job_role
        )

        print(
            "========================================"
        )

        # ====================================================
        # RESULTS
        # ====================================================

        results = {

            "profile": None,

            "skill_gap": None,

            "companies": None,

            "jobs": [],

            "roadmap": None,

            "interview": None,

            "decision": None
        }

        # ====================================================
        # LEARNING
        # ====================================================

        if request_type == "learning":

            print(
                "Running Skill Gap Agent..."
            )

            skill_gap = (
                self.skill_gap_agent.run(
                    skills,
                    job_role,
                    chat_history=chat_history
                )
            )

            results["skill_gap"] = (
                skill_gap
            )

            print(
                "Running Learning Agent..."
            )

            roadmap = (
                self.learning_agent.run(

                    skill_gap=skill_gap,

                    skills=skills,

                    job_role=job_role,

                    question=question,

                    chat_history=chat_history
                )
            )

            results["roadmap"] = (
                roadmap
            )

            self.save_execution_history(
                request_type,
                name,
                job_role,
                results
            )

            return results

        # ====================================================
        # SKILL GAP
        # ====================================================

        if request_type == "skill":

            print(
                "Running Skill Gap Agent..."
            )

            skill_gap = (
                self.skill_gap_agent.run(
                    skills,
                    job_role,
                    chat_history=chat_history
                )
            )

            results["skill_gap"] = (
                skill_gap
            )

            self.save_execution_history(
                request_type,
                name,
                job_role,
                results
            )

            return results

        # ====================================================
        # INTERVIEW
        # ====================================================

        if request_type == "interview":

            print(
                "Running Interview Agent..."
            )

            interview = (
                self.interview_agent.run(

                    role=job_role,

                    skills=skills,

                    question=question,

                    chat_history=chat_history
                )
            )

            results["interview"] = (
                interview
            )

            self.save_execution_history(
                request_type,
                name,
                job_role,
                results
            )

            return results

        # ====================================================
        # COMPANY
        # ====================================================

        if request_type == "company":

            print(
                "\n******** COMPANY ANALYSIS ********"
            )

            # --------------------------------------------
            # JOB SEARCH
            # --------------------------------------------

            print(
                "Step 1: Job Search Tool"
            )

            jobs = self.search_jobs(

                job_role,

                skills
            )

            results["jobs"] = jobs

            print(
                "Step 2: Jobs found:",
                len(jobs)
            )

            # --------------------------------------------
            # COMPANY AGENT
            # --------------------------------------------

            print(
                "Step 3: Company Agent"
            )

            companies = (
                self.company_agent.run(

                    skills,

                    cgpa,

                    job_role,

                    jobs,

                    chat_history=chat_history
                )
            )

            results["companies"] = (
                companies
            )

            print(
                "******** COMPANY ANALYSIS COMPLETE ********\n"
            )

            self.save_execution_history(
                request_type,
                name,
                job_role,
                results
            )

            return results

        # ====================================================
        # PLACEMENT
        # ====================================================

        if request_type == "placement":

            print(
                "Running Profile Agent..."
            )

            profile = (
                self.profile_agent.run(

                    name,

                    branch,

                    year,

                    cgpa,

                    skills,

                    projects=projects,

                    experience=experience,

                    certifications=certifications
                )
            )

            results["profile"] = (
                profile
            )

            print(
                "Running Skill Gap Agent..."
            )

            skill_gap = (
                self.skill_gap_agent.run(

                    skills,

                    job_role,

                    chat_history=chat_history
                )
            )

            results["skill_gap"] = (
                skill_gap
            )

            print(
                "Running Job Search Tool..."
            )

            jobs = self.search_jobs(

                job_role,

                skills
            )

            results["jobs"] = jobs

            print(
                "Running Company Agent..."
            )

            companies = (
                self.company_agent.run(

                    skills,

                    cgpa,

                    job_role,

                    jobs,

                    chat_history=chat_history
                )
            )

            results["companies"] = (
                companies
            )

            print(
                "Running Decision Agent..."
            )

            decision = (
                self.decision_agent.run(

                    self._safe(profile),

                    self._safe(skill_gap),

                    self._safe(companies),

                    self._safe(jobs),

                    self._safe(None),

                    self._safe(None),

                    chat_history=chat_history
                )
            )

            results["decision"] = (
                decision
            )

            self.save_execution_history(
                request_type,
                name,
                job_role,
                results
            )

            return results

        # ====================================================
        # CAREER
        # ====================================================

        if request_type == "career":

            print(
                "Running Profile Agent..."
            )

            profile = (
                self.profile_agent.run(

                    name,

                    branch,

                    year,

                    cgpa,

                    skills,

                    projects=projects,

                    experience=experience,

                    certifications=certifications
                )
            )

            results["profile"] = (
                profile
            )

            print(
                "Running Skill Gap Agent..."
            )

            skill_gap = (
                self.skill_gap_agent.run(

                    skills,

                    job_role,

                    chat_history=chat_history
                )
            )

            results["skill_gap"] = (
                skill_gap
            )

            print(
                "Running Learning Agent..."
            )

            roadmap = (
                self.learning_agent.run(

                    skill_gap=skill_gap,

                    skills=skills,

                    job_role=job_role,

                    question=question,

                    chat_history=chat_history
                )
            )

            results["roadmap"] = (
                roadmap
            )

            print(
                "Running Decision Agent..."
            )

            decision = (
                self.decision_agent.run(

                    self._safe(profile),

                    self._safe(skill_gap),

                    self._safe(None),

                    self._safe([]),

                    self._safe(roadmap),

                    self._safe(None),

                    chat_history=chat_history
                )
            )

            results["decision"] = (
                decision
            )

            self.save_execution_history(
                request_type,
                name,
                job_role,
                results
            )

            return results

        # ====================================================
        # GENERAL / FULL ANALYSIS
        # ====================================================

        print(
            "Running Full Career Analysis..."
        )

        # --------------------------------------------
        # PROFILE
        # --------------------------------------------

        print(
            "Profile Agent"
        )

        profile = (
            self.profile_agent.run(

                name,

                branch,

                year,

                cgpa,

                skills,

                projects=projects,

                experience=experience,

                certifications=certifications
            )
        )

        results["profile"] = (
            profile
        )

        # --------------------------------------------
        # SKILL GAP
        # --------------------------------------------

        print(
            "Skill Gap Agent"
        )

        skill_gap = (
            self.skill_gap_agent.run(

                skills,

                job_role,

                chat_history=chat_history
            )
        )

        results["skill_gap"] = (
            skill_gap
        )

        # --------------------------------------------
        # JOB SEARCH
        # --------------------------------------------

        print(
            "Job Search Tool"
        )

        jobs = self.search_jobs(

            job_role,

            skills
        )

        results["jobs"] = jobs

        # --------------------------------------------
        # COMPANY
        # --------------------------------------------

        print(
            "Company Agent"
        )

        companies = (
            self.company_agent.run(

                skills,

                cgpa,

                job_role,

                jobs,

                chat_history=chat_history
            )
        )

        results["companies"] = (
            companies
        )

        # --------------------------------------------
        # LEARNING
        # --------------------------------------------

        print(
            "Learning Agent"
        )

        roadmap = (
            self.learning_agent.run(

                skill_gap=skill_gap,

                skills=skills,

                job_role=job_role,

                question=question,

                chat_history=chat_history
            )
        )

        results["roadmap"] = (
            roadmap
        )

        # --------------------------------------------
        # INTERVIEW
        # --------------------------------------------

        print(
            "Interview Agent"
        )

        interview = (
            self.interview_agent.run(

                role=job_role,

                skills=skills,

                question=question,

                chat_history=chat_history
            )
        )

        results["interview"] = (
            interview
        )

        # --------------------------------------------
        # DECISION
        #
        # Same _safe() treatment as the other branches, for
        # consistency, even though these six values are almost
        # always populated by this point in the full-analysis
        # path.
        # --------------------------------------------

        print(
            "Decision Agent"
        )

        decision = (
            self.decision_agent.run(

                self._safe(profile),

                self._safe(skill_gap),

                self._safe(companies),

                self._safe(jobs),

                self._safe(roadmap),

                self._safe(interview),

                chat_history=chat_history
            )
        )

        results["decision"] = (
            decision
        )

        # ====================================================
        # SAVE HISTORY
        # ====================================================

        self.save_execution_history(

            request_type,

            name,

            job_role,

            results
        )

        return results

    # ========================================================
    # AUTOMATED FULL WORKFLOW (with live progress)
    #
    # Same 7-step pipeline as the "general" branch of run()
    # above, but accepts an on_step(step_number, total_steps,
    # label, status) callback so a caller (e.g. the UI) can
    # show real incremental progress instead of one long,
    # silent spinner while all 7 LLM calls run sequentially.
    #
    # `status` passed to on_step is one of: "running", "done".
    # Kept as a separate method (rather than adding a callback
    # param to run() itself) so the already-tested run() code
    # path is never touched by this feature.
    # ========================================================

    def run_full_workflow(
        self,
        name,
        branch,
        year,
        cgpa,
        skills,
        job_role,
        question="",
        chat_history=DEFAULT_CHAT_HISTORY,
        on_step=None,
        projects="Not provided",
        experience="Not provided",
        certifications="Not provided"
    ):

        def notify(step_number, total_steps, label, status):
            if on_step:
                try:
                    on_step(step_number, total_steps, label, status)
                except Exception as callback_error:
                    print("on_step callback error:", callback_error)

        skills = self.normalize_skills(skills)
        job_role = str(job_role).strip() if job_role else ""
        chat_history = chat_history or DEFAULT_CHAT_HISTORY
        projects = projects or "Not provided"
        experience = experience or "Not provided"
        certifications = certifications or "Not provided"

        total_steps = 7

        results = {
            "profile": None,
            "skill_gap": None,
            "companies": None,
            "jobs": [],
            "roadmap": None,
            "interview": None,
            "decision": None
        }

        notify(1, total_steps, "Student Profile", "running")
        profile = self.profile_agent.run(
            name, branch, year, cgpa, skills,
            projects=projects, experience=experience,
            certifications=certifications
        )
        results["profile"] = profile
        notify(1, total_steps, "Student Profile", "done")

        notify(2, total_steps, "Skill Gap Analysis", "running")
        skill_gap = self.skill_gap_agent.run(
            skills, job_role, chat_history=chat_history
        )
        results["skill_gap"] = skill_gap
        notify(2, total_steps, "Skill Gap Analysis", "done")

        notify(3, total_steps, "Job Search", "running")
        jobs = self.search_jobs(job_role, skills)
        results["jobs"] = jobs
        notify(3, total_steps, "Job Search", "done")

        notify(4, total_steps, "Company Matching", "running")
        companies = self.company_agent.run(
            skills, cgpa, job_role, jobs, chat_history=chat_history
        )
        results["companies"] = companies
        notify(4, total_steps, "Company Matching", "done")

        notify(5, total_steps, "Learning Roadmap", "running")
        roadmap = self.learning_agent.run(
            skill_gap=skill_gap,
            skills=skills,
            job_role=job_role,
            question=question,
            chat_history=chat_history
        )
        results["roadmap"] = roadmap
        notify(5, total_steps, "Learning Roadmap", "done")

        notify(6, total_steps, "Interview Preparation", "running")
        interview = self.interview_agent.run(
            role=job_role,
            skills=skills,
            question=question,
            chat_history=chat_history
        )
        results["interview"] = interview
        notify(6, total_steps, "Interview Preparation", "done")

        notify(7, total_steps, "Placement Decision", "running")
        decision = self.decision_agent.run(
            self._safe(profile),
            self._safe(skill_gap),
            self._safe(companies),
            self._safe(jobs),
            self._safe(roadmap),
            self._safe(interview),
            chat_history=chat_history
        )
        results["decision"] = decision
        notify(7, total_steps, "Placement Decision", "done")

        self.save_execution_history("general", name, job_role, results)

        return results