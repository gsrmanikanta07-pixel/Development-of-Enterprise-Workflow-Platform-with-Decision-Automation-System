import sys
from pathlib import Path

# Make the project root importable when Streamlit runs this
# script from inside ui/.
sys.path.append(str(Path(__file__).resolve().parent.parent))

import re
import streamlit as st

from authentication import register_user, login_user

from coordination_engine import CoordinationEngine

from utils.chat_state import (
    initialize_chat_state,
    add_message,
    get_messages,
    clear_messages,
    classify_question,
    get_recent_history_text,
)

from utils.student_store import (
    save_student_profile,
    load_student_profile,
)

from utils.llm_retry import is_rate_limit_error

from reports.pdf_report import generate_pdf_report

# ============================================================
# CURRENT STUDENT ID
#
# The portal currently has a single hardcoded demo login
# ("admin"). This constant is the key used to persist that
# student's profile to disk across app restarts (long-term
# memory). If real multi-user auth is added later, replace this
# with the authenticated username.
# ============================================================




# ============================================================
# PAGE CONFIG
# ============================================================

st.set_page_config(
    page_title="Placement Portal",
    page_icon="🎓",
    layout="wide",
)


# ============================================================
# GLOBAL STYLING
#
# Consistent card/section styling applied across every page,
# on top of the dark theme set in .streamlit/config.toml.
# ============================================================

def inject_custom_css():

    st.markdown(
        """
        <style>

        /* Tighter, more professional heading spacing */
        h1 {
            letter-spacing: -0.02em;
            padding-bottom: 0.2rem;
        }

        /* Card-style containers for result sections */
        div[data-testid="stExpander"] {
            border: 1px solid rgba(250, 250, 250, 0.12);
            border-radius: 10px;
        }

        /* Metric cards */
        div[data-testid="stMetric"] {
            background-color: rgba(250, 250, 250, 0.04);
            border: 1px solid rgba(250, 250, 250, 0.10);
            border-radius: 10px;
            padding: 14px 16px;
        }

        /* Buttons: subtle lift on hover */
        div[data-testid="stButton"] button {
            border-radius: 8px;
            transition: transform 0.15s ease, opacity 0.15s ease;
        }
        div[data-testid="stButton"] button:hover {
            transform: translateY(-1px);
            opacity: 0.92;
        }

        /* Sidebar branding spacing */
        section[data-testid="stSidebar"] .stTitle {
            margin-bottom: 0;
        }

        </style>
        """,
        unsafe_allow_html=True,
    )


inject_custom_css()


# ============================================================
# LOGIN
# ============================================================
def login_page():

    st.title("🎓 Placement Portal")
    st.subheader("AI-Powered Career & Placement Assistant")

    login_tab, register_tab = st.tabs(["🔐 Login", "📝 Create Profile"])

    # ========================================================
    # LOGIN
    # ========================================================

    with login_tab:

        username = st.text_input(
            "Username",
            key="login_username"
        )

        password = st.text_input(
            "Password",
            type="password",
            key="login_password"
        )

        if st.button(
            "🔐 Login",
            use_container_width=True
        ):

            user = login_user(
                username,
                password
            )

            if user:

                st.session_state.logged_in = True
                st.session_state.username = username.strip().lower()

                # Load this user's saved profile
                st.session_state.student = (
                    load_student_profile(
    st.session_state.username) or {}
                )

                st.rerun()

            else:

                st.error(
                    "❌ Invalid username or password."
                )

    # ========================================================
    # CREATE PROFILE / REGISTER
    # ========================================================

    with register_tab:

        new_username = st.text_input(
            "Create Username",
            key="register_username"
        )

        new_password = st.text_input(
            "Create Password",
            type="password",
            key="register_password"
        )

        confirm_password = st.text_input(
            "Confirm Password",
            type="password",
            key="confirm_password"
        )

        if st.button(
            "📝 Create Profile",
            use_container_width=True
        ):

            if not new_username or not new_password:

                st.warning(
                    "Please enter a username and password."
                )

            elif new_password != confirm_password:

                st.error(
                    "❌ Passwords do not match."
                )

            else:

                success = register_user(
                    new_username,
                    new_password
                )

                if success:

                    st.success(
                        "✅ Profile created successfully. "
                        "You can now login."
                    )

                else:

                    st.error(
                        "❌ Username already exists."
                    )
# ============================================================
# PROFILE EXTRACTION
# ============================================================

def extract_profile(text):
    profile = {}
    text = (text or "").strip()

    # Supports both multiline and one-line input.
    # Example: Name: Sampath Branch: CSD Year: 3rd Year
    label_pattern = (
        r"(name|branch|year|cgpa|technical\s+skills?|"
        r"skills?|target\s+role|job\s+role|target\s+job|"
        r"profession|career|role)\s*:"
    )

    text = re.sub(
        rf"\s+(?={label_pattern})",
        "\n",
        text,
        flags=re.IGNORECASE,
    )

    def get_field(pattern):
        match = re.search(pattern, text, re.IGNORECASE)
        return match.group(1).strip() if match else ""

    # Name
    name = get_field(
        r"(?:^|\n)\s*name\s*:\s*(.+?)(?=\n|$)"
    )
    if name:
        profile["name"] = name
    else:
        match = re.search(
            r"\bmy\s+name\s+is\s+([A-Za-z][A-Za-z .'-]*?)"
            r"(?=\s*,|\s+and\b|\s+i\s+am\b|$)",
            text,
            re.IGNORECASE,
        )
        if match:
            profile["name"] = match.group(1).strip()

    # Branch
    branch = get_field(
        r"(?:^|\n)\s*branch\s*:\s*(.+?)(?=\n|$)"
    )
    if branch:
        profile["branch"] = branch
    else:
        branch_patterns = [
            (r"computer science and design", "Computer Science and Design"),
            (r"computer science and engineering\s*\(\s*data science\s*\)", "CSE (Data Science)"),
            (r"cse\s*\(\s*ds\s*\)", "CSE (Data Science)"),
            (r"computer science and engineering", "Computer Science and Engineering"),
            (r"\bcse\b", "CSE"),
            (r"\bcsd\b", "CSD"),
            (r"information technology", "Information Technology"),
            (r"\bit\b", "Information Technology"),
            (r"electronics and communication", "Electronics and Communication Engineering"),
            (r"\bece\b", "ECE"),
            (r"mechanical engineering", "Mechanical Engineering"),
            (r"\bme\b", "Mechanical Engineering"),
            (r"civil engineering", "Civil Engineering"),
        ]

        for pattern, branch_name in branch_patterns:
            if re.search(pattern, text, re.IGNORECASE):
                profile["branch"] = branch_name
                break

    # Year
    year = get_field(
        r"(?:^|\n)\s*year\s*:\s*(.+?)(?=\n|$)"
    )
    if year:
        year_match = re.search(
            r"(1st|2nd|3rd|4th)", year, re.IGNORECASE
        )
        profile["year"] = (
            year_match.group(1) if year_match else year
        )
    else:
        match = re.search(
            r"\b(1st|2nd|3rd|4th)\s*(?:year|yr)\b",
            text,
            re.IGNORECASE,
        )
        if match:
            profile["year"] = match.group(1)

    # CGPA
    match = re.search(
        r"\bcgpa\s*(?:is|=|:)?\s*"
        r"(10(?:\.0+)?|[0-9](?:\.[0-9]+)?)\b",
        text,
        re.IGNORECASE,
    )
    if match:
        cgpa_value = float(match.group(1))
        if 0 <= cgpa_value <= 10:
            profile["cgpa"] = cgpa_value

    # Skills
    skills = get_field(
        r"(?:^|\n)\s*(?:technical\s+)?skills?\s*:\s*(.+?)(?=\n|$)"
    )
    if skills:
        profile["skills"] = skills
    else:
        match = re.search(
            r"\b(?:i\s+know|my\s+skills?\s+are|"
            r"i\s+have\s+skills?\s+in|skills?\s+include)\s+(.+?)"
            r"(?=\s+target\b|\s+my\s+target\b|$)",
            text,
            re.IGNORECASE,
        )
        if match:
            profile["skills"] = match.group(1).strip()

    # Target role
    role = get_field(
        r"(?:^|\n)\s*(?:target\s+role|job\s+role|target\s+job|"
        r"role|profession|career)\s*:\s*(.+?)(?=\n|$)"
    )
    if role and "?" not in role:
        profile["job_role"] = role
    else:
        match = re.search(
            r"\b(?:i\s+want\s+to\s+become|i\s+want\s+to\s+be|"
            r"i\s+want\s+to\s+work\s+as)\s+(?:a|an)\s+(.+?)"
            r"(?=\s+and\s+|\s+with\s+|\s+using\s+|\s+because\s+|$)",
            text,
            re.IGNORECASE,
        )
        if match:
            profile["job_role"] = match.group(1).strip()

    # ========================================================
    # PROJECTS
    # ========================================================

    projects = get_field(
        r"(?:^|\n)\s*projects?\s*:\s*(.+?)(?=\n|$)"
    )
    if projects:
        profile["projects"] = projects
    else:
        match = re.search(
            r"\bi\s+(?:built|created|made|worked\s+on|developed)\s+"
            r"(?:a|an|the)?\s*project[s]?\s+(?:on|in|using|with|for)?\s*"
            r"(.+?)(?=\.|$|\n)",
            text,
            re.IGNORECASE,
        )
        if match:
            profile["projects"] = match.group(1).strip()

    # ========================================================
    # EXPERIENCE
    # ========================================================

    experience = get_field(
        r"(?:^|\n)\s*(?:work\s+)?experience\s*:\s*(.+?)(?=\n|$)"
    )
    if experience:
        profile["experience"] = experience
    else:
        match = re.search(
            r"\bi\s+(?:did|completed|have|had)\s+(?:an?\s+)?"
            r"internship\s+(?:at|with|in|as)?\s*(.+?)(?=\.|$|\n)",
            text,
            re.IGNORECASE,
        )
        if match:
            profile["experience"] = match.group(1).strip()

    # ========================================================
    # CERTIFICATIONS
    # ========================================================

    certifications = get_field(
        r"(?:^|\n)\s*certifications?\s*:\s*(.+?)(?=\n|$)"
    )
    if certifications:
        profile["certifications"] = certifications
    else:
        match = re.search(
            r"\bi\s+(?:completed|have|did|earned)\s+(?:a|an|the)?\s*"
            r"certificat(?:e|ion)[s]?\s+(?:in|on|from|for)?\s*"
            r"(.+?)(?=\.|$|\n)",
            text,
            re.IGNORECASE,
        )
        if match:
            profile["certifications"] = match.group(1).strip()

    # ========================================================
    # EXPLICIT "I HAVE NONE OF THESE" DECLARATION
    #
    # Lets a genuine fresher with no projects/experience/certs
    # yet explicitly say so, instead of being stuck unable to
    # get a placement readiness verdict. Distinct from simply
    # not mentioning these fields at all (which leaves them
    # "Not provided" without unlocking the readiness gate).
    # ========================================================

    decline_phrases = [
        "no projects", "i have no projects", "i don't have any projects",
        "dont have any projects", "no experience", "i have no experience",
        "i don't have any experience", "dont have any experience",
        "no certifications", "no certificates", "i have no certifications",
        "i don't have any certifications", "i have none of these",
        "none of these", "no projects or experience",
        "no experience or projects", "i don't have any of these",
        "dont have any of these",
    ]

    text_lower = text.lower().strip()

    if (
        any(phrase in text_lower for phrase in decline_phrases)
        or text_lower in ("none", "no", "nothing", "not yet", "n/a", "na")
    ):
        profile["extra_info_declined"] = True

    return profile


# ============================================================
# READINESS INFO GATE
#
# A placement/career/general "readiness" verdict grounded in
# ONLY skills + CGPA is shallow -- a real assessor would ask
# about projects, experience, or certifications first. This
# checks whether the student has provided at least one of
# those, or explicitly said they have none yet (the escape
# hatch for genuine freshers), before such a verdict is given.
# ============================================================

def has_sufficient_readiness_info(student):

    if student.get("extra_info_declined"):
        return True

    for field in ("projects", "experience", "certifications"):
        value = student.get(field, "")
        if value and str(value).strip():
            return True

    return False


# ============================================================
# PROFILE UPDATE DETECTION
# ============================================================

def is_profile_update(question):

    question_lower = question.lower().strip()

    explicit_fields = [

        "name:",
        "branch:",
        "year:",
        "cgpa:",
        "skills:",
        "skill:",
        "technical skills:",
        "target role:",
        "job role:",
        "target job:",
        "profession:",
        "career:",
        "role:",
        "projects:",
        "project:",
        "experience:",
        "work experience:",
        "certifications:",
        "certificates:",
    ]

    for field in explicit_fields:

        if field in question_lower:

            return True

    natural_profile_phrases = [

        "my name is",
        "my cgpa is",
        "my cgpa=",
        "my skills are",
        "my skill is",
        "i know",
        "i have skills in",
        "i am studying",
        "i'm studying",
        "i am a 1st year",
        "i am a 2nd year",
        "i am a 3rd year",
        "i am a 4th year",
        "i'm a 1st year",
        "i'm a 2nd year",
        "i'm a 3rd year",
        "i'm a 4th year",
        "i want to become",
        "i want to be a",
        "i want to be an",
        "i want to work as",
        "i built",
        "i created",
        "i made a project",
        "i worked on",
        "i developed",
        "i did an internship",
        "i completed an internship",
        "i completed a certification",
        "i earned a certification",
        "no projects",
        "no experience",
        "no certifications",
        "no certificates",
        "i have no projects",
        "i have no experience",
        "i have no certifications",
        "i don't have any projects",
        "i don't have any experience",
        "i don't have any certifications",
        "i have none of these",
    ]

    for phrase in natural_profile_phrases:

        if phrase in question_lower:

            return True

    # Bare escape-hatch replies ("none", "no", "nothing", etc.)
    # answering the readiness-info prompt should also count as
    # a profile update (it sets extra_info_declined).
    if question_lower in ("none", "no", "nothing", "not yet", "n/a", "na"):
        return True

    return False


# ============================================================
# SIDEBAR
# ============================================================

def show_sidebar():

    with st.sidebar:

        st.title("🎓 Placement Portal")

        st.divider()

        page = st.radio(
            "Navigation",
            [
                "🤖 AI Career Assistant",
                "📊 Dashboard",
                "👤 Student Profile",
                "⚡ Auto Workflow",
                "📈 Skill Gap Analysis",
                "🏢 Company Recommendation",
                "📚 Learning Roadmap",
                "🎤 Interview Preparation",
                "🎯 Placement Decision",
                "📄 Reports",
            ],
        )

        st.divider()

        if st.button(
            "🧹 Clear Chat",
            use_container_width=True,
        ):

            clear_messages()

            st.rerun()

        if st.button(
            "🚪 Logout",
            use_container_width=True,
            ):

            st.session_state.logged_in = False
            st.session_state.username = ""
            st.session_state.student = {}

            clear_messages()

            st.rerun()

    return page


# ============================================================
# SHOW PROFILE
# ============================================================

def show_profile():

    st.title("👤 Student Profile")

    student = st.session_state.get(
        "student",
        {},
    )

    if not student:

        st.info(
            "No student profile has been created yet."
        )

        return

    col1, col2 = st.columns(2)

    with col1:

        st.write(
            "**Name:**",
            student.get(
                "name",
                "Not provided",
            ),
        )

        st.write(
            "**Branch:**",
            student.get(
                "branch",
                "Not provided",
            ),
        )

        st.write(
            "**Year:**",
            student.get(
                "year",
                "Not provided",
            ),
        )

    with col2:

        st.write(
            "**CGPA:**",
            student.get(
                "cgpa",
                "Not provided",
            ),
        )

        st.write(
            "**Skills:**",
            student.get(
                "skills",
                "Not provided",
            ),
        )

        st.write(
            "**Target Role:**",
            student.get(
                "job_role",
                "Not provided",
            ),
        )

    st.divider()

    st.subheader("Additional Details")

    st.write(
        "**Projects:**",
        student.get("projects", "Not provided"),
    )

    st.write(
        "**Experience:**",
        student.get("experience", "Not provided"),
    )

    st.write(
        "**Certifications:**",
        student.get("certifications", "Not provided"),
    )

    if (
        not student.get("projects")
        and not student.get("experience")
        and not student.get("certifications")
        and not student.get("extra_info_declined")
    ):
        st.info(
            "Adding at least one of projects, experience, or "
            "certifications (or telling the assistant you have "
            "none yet) unlocks placement readiness and career "
            "guidance answers."
        )


# ============================================================
# DASHBOARD
# ============================================================

def show_dashboard():

    st.title("📊 Dashboard")

    student = st.session_state.get(
        "student",
        {},
    )

    results = st.session_state.get(
        "results",
        {},
    )

    col1, col2, col3, col4 = st.columns(4)

    with col1:

        st.metric(
            "Students Analyzed",
            "150+",
        )

    with col2:

        st.metric(
            "Companies",
            "50+",
        )

    with col3:

        st.metric(
            "Career Reports",
            "500+",
        )

    with col4:

        st.metric(
            "Accuracy",
            "95%",
        )

    st.divider()

    st.subheader("Current Student")

    st.write(
        f"**Name:** "
        f"{student.get('name', 'Not provided')}"
    )

    st.write(
        f"**Target Role:** "
        f"{student.get('job_role', 'Not provided')}"
    )

    if results:

        st.divider()

        st.subheader("Latest Analysis")

        jobs = results.get(
            "jobs",
            [],
        )

        if isinstance(jobs, list):

            jobs_count = len(jobs)

        elif isinstance(jobs, dict):

            jobs_count = len(jobs)

        elif jobs:

            jobs_count = 1

        else:

            jobs_count = 0

        result_col1, result_col2, result_col3 = st.columns(3)

        with result_col1:

            st.metric(
                "Jobs Found",
                jobs_count,
            )

        with result_col2:

            st.metric(
                "Skill Gap",
                "Available"
                if results.get("skill_gap")
                else "Not Available",
            )

        with result_col3:

            st.metric(
                "Placement Decision",
                "Available"
                if results.get("decision")
                else "Not Available",
            )


# ============================================================
# AUTOMATED FULL WORKFLOW
#
# One-click automation: runs the entire 7-step agent pipeline
# (profile -> skill gap -> job search -> company matching ->
# learning roadmap -> interview prep -> placement decision)
# with a live, step-by-step progress tracker, instead of the
# student having to visit each page and ask separately.
# ============================================================

def show_auto_workflow():

    st.title("⚡ Auto Workflow")

    st.caption(
        "Run the full career analysis pipeline in one click: "
        "profile, skill gap, company matching, learning roadmap, "
        "interview prep, and placement decision, all in sequence."
    )

    st.divider()

    student = st.session_state.get("student", {})

    required_fields = ["name", "skills", "job_role"]
    missing = [f for f in required_fields if not student.get(f)]

    if missing:

        st.warning(
            "Your profile is incomplete. Please provide at least "
            "your **name**, **skills**, and **target role** "
            "(via the AI Career Assistant chat or the Student "
            "Profile page) before running the automated workflow.\n\n"
            f"Missing: {', '.join(missing)}"
        )

        return

    if not has_sufficient_readiness_info(student):

        st.warning(
            "The workflow ends in a placement readiness verdict, "
            "which needs more than just skills and CGPA to be "
            "meaningful. Please add at least one of **projects**, "
            "**experience**, or **certifications** on the Student "
            "Profile page or via chat (e.g. `Projects: Built a "
            "dashboard using Python`) -- or tell the assistant "
            "\"I have no projects or experience yet\" if that's "
            "genuinely the case."
        )

        return

    st.info(
        f"**Student:** {student.get('name')}  \n"
        f"**Target Role:** {student.get('job_role')}  \n"
        f"**Skills:** {student.get('skills')}"
    )

    if not st.button(
        "🚀 Run Automated Workflow",
        use_container_width=True,
    ):
        return

    name = student.get("name", "")
    branch = student.get("branch", "")
    year = student.get("year", "")
    cgpa = student.get("cgpa", "")
    skills = student.get("skills", "")
    job_role = student.get("job_role", "")

    chat_history = get_recent_history_text(max_messages=6)

    step_labels = [
        "Student Profile",
        "Skill Gap Analysis",
        "Job Search",
        "Company Matching",
        "Learning Roadmap",
        "Interview Preparation",
        "Placement Decision",
    ]

    with st.status(
        "Running automated career workflow...",
        expanded=True,
    ) as status_box:

        def on_step(step_number, total_steps, label, step_status):

            if step_status == "running":
                st.write(f"⏳ Step {step_number}/{total_steps}: {label}...")
            else:
                st.write(f"✅ Step {step_number}/{total_steps}: {label} done")

            status_box.update(
                label=f"Running: {label} "
                      f"({step_number}/{len(step_labels)})"
            )

        try:

            engine = CoordinationEngine()

            results = engine.run_full_workflow(
                name,
                branch,
                year,
                cgpa,
                skills,
                job_role,
                question="Give me a complete career readiness analysis.",
                chat_history=chat_history,
                on_step=on_step,
                projects=student.get("projects", "Not provided"),
                experience=student.get("experience", "Not provided"),
                certifications=student.get("certifications", "Not provided"),
            )

            st.session_state["results"] = results

            status_box.update(
                label="Workflow complete",
                state="complete",
                expanded=False,
            )

        except Exception as error:

            import traceback
            traceback.print_exc()

            status_box.update(
                label="Workflow failed",
                state="error",
            )

            if is_rate_limit_error(str(error)):
                st.error(
                    "⏳ Rate limit reached partway through the "
                    "workflow. Please wait ~20 seconds and try "
                    "again."
                )
            else:
                st.error(f"❌ Workflow failed: {error}")

            return

    st.success("✅ Automated workflow complete.")

    st.markdown("### 🎯 Placement Decision")
    st.markdown(str(results.get("decision", "No decision available.")))

    st.info(
        "Full details for every step (skill gap, companies, "
        "roadmap, interview prep) are available on the "
        "**Reports** page, including the PDF download."
    )


# ============================================================
# ANALYSIS PAGES
# ============================================================

def show_analysis_page(
    title,
    analysis_type,
):

    st.title(title)

    question_map = {

        "skill":
            "Analyze my skill gap.",

        "company":
            "What companies match my profile?",

        "learning":
            "Which skills should I learn?",

        "interview":
            "How should I prepare for interviews?",

        "placement":
            "Am I ready for placements?",
    }

    question = question_map.get(
        analysis_type,
        "Give me career guidance.",
    )

    if st.button(
        "🚀 Run AI Analysis",
        use_container_width=True,
    ):

        with st.spinner(
            "🤖 AI agents are analyzing your profile..."
        ):

            response = run_analysis(
                question,
                analysis_type,
            )

        st.markdown(response)


# ============================================================
# SHOW CHAT
# ============================================================

def show_chat():

    st.title("🤖 AI Career Assistant")

    st.caption(
        "Your personal AI assistant for placements, skills, "
        "companies, learning, interviews and career planning."
    )

    st.divider()

    initialize_chat_state()

    if "student" not in st.session_state:

        st.session_state.student = {}

    # ========================================================
    # CHAT HISTORY
    # ========================================================

    for message in get_messages():

        with st.chat_message(
            message["role"]
        ):

            st.markdown(
                message["content"]
            )

    # ========================================================
    # CHAT INPUT
    # ========================================================

    question = st.chat_input(
        "Ask about companies, skills, learning, interviews or your career..."
    )

    if not question:

        return

    add_message(
        "user",
        question,
    )

    with st.chat_message("user"):

        st.markdown(question)

    with st.chat_message("assistant"):

        with st.spinner(
            "🤖 Analyzing..."
        ):

            response = generate_response(
                question,
            )

        st.markdown(response)

    add_message(
        "assistant",
        response,
    )


# ============================================================
# GENERATE RESPONSE
# ============================================================

def generate_response(question):

    question_lower = question.lower().strip()

    # ========================================================
    # PROFILE UPDATE
    # ========================================================

    if is_profile_update(question):

        extracted = extract_profile(
            question,
        )

        if extracted:

            if "student" not in st.session_state:

                st.session_state.student = {}

            student = st.session_state.student

            for field, value in extracted.items():

                if (
                    value is not None
                    and str(value).strip()
                ):

                    student[field] = value

            st.session_state.student = student

            # Persist to disk (long-term memory) so the profile
            # survives a page refresh or app restart, not just
            # this browser session.
            save_student_profile(
    st.session_state.username,
    student
)
            return f"""
### ✅ Profile Updated Successfully

**Name:** {student.get("name", "Not provided")}

**Branch:** {student.get("branch", "Not provided")}

**Year:** {student.get("year", "Not provided")}

**CGPA:** {student.get("cgpa", "Not provided")}

**Technical Skills:** {student.get("skills", "Not provided")}

**Target Role:** {student.get("job_role", "Not provided")}

**Projects:** {student.get("projects", "Not provided")}

**Experience:** {student.get("experience", "Not provided")}

**Certifications:** {student.get("certifications", "Not provided")}

Your updated profile will be used for future AI analysis.

You can now ask your original question again (e.g. "Am I ready for placements?").
"""

    # ========================================================
    # SHOW PROFILE
    # ========================================================

    profile_display_phrases = [
    "show my profile",
    "what is my profile",
    "what's my profile",
    "display my profile",
    "view my profile",
    ]

    company_request_phrases = [
    "what companies",
    "which companies",
    "what jobs",
    "which jobs",
    "company recommendation",
    "job recommendation",
    "match my profile",
    "matches my profile",
    ]

    is_profile_display_request = (
        any(
        phrase in question_lower
        for phrase in profile_display_phrases
        )
        and not any(
        phrase in question_lower
        for phrase in company_request_phrases
        )
    )

    if is_profile_display_request:


        student = st.session_state.get(
            "student",
            {},
        )

        return f"""
### 👤 Your Current Profile

**Name:** {student.get("name", "Not provided")}

**Branch:** {student.get("branch", "Not provided")}

**Year:** {student.get("year", "Not provided")}

**CGPA:** {student.get("cgpa", "Not provided")}

**Technical Skills:** {student.get("skills", "Not provided")}

**Target Role:** {student.get("job_role", "Not provided")}
"""

    # ========================================================
    # SHOW CGPA
    # ========================================================

    if any(
        phrase in question_lower
        for phrase in [
            "what is my cgpa",
            "what's my cgpa",
            "tell me my cgpa",
            "show my cgpa",
        ]
    ):

        student = st.session_state.get(
            "student",
            {},
        )

        return (
            "### 📊 Your CGPA\n\n"
            f"Your current CGPA is **"
            f"{student.get('cgpa', 'Not provided')}**."
        )

    # ========================================================
    # SHOW SKILLS
    # ========================================================

    if any(
        phrase in question_lower
        for phrase in [
            "what are my skills",
            "what is my skill",
            "show my skills",
            "tell me my skills",
        ]
    ):

        student = st.session_state.get(
            "student",
            {},
        )

        return (
            "### 💻 Your Current Skills\n\n"
            f"**{student.get('skills', 'Not provided')}**"
        )

    # ========================================================
    # EVERYTHING ELSE -> SHARED CLASSIFIER
    #
    # This replaces the old chain of is_company_question(),
    # is_learning_question() and separate if/elif keyword
    # checks. classify_question() is the SAME function used
    # inside coordination_engine.py, so whatever type is
    # chosen here is guaranteed to match what the engine runs.
    # ========================================================

    analysis_type = classify_question(question)

    return run_analysis(
        question,
        analysis_type,
    )


# ============================================================
# FORMAT RESULT
# ============================================================

def format_analysis_result(
    results,
    analysis_type,
):

    if not results:

        return (
            "⚠️ No analysis results were returned."
        )

    if analysis_type == "company":

        companies = results.get(
            "companies",
            "",
        )

        jobs = results.get(
            "jobs",
            [],
        )

        if companies:

            return (
                "### 🏢 Companies Matching Your Profile\n\n"
                + str(companies)
            )

        if jobs:

            return (
                "### 🏢 Matching Job Opportunities\n\n"
                + str(jobs)
            )

        return """
### 🏢 Company Matching

No matching company or job information was returned.

The system could not find suitable opportunities in the
available job data.
"""

    # ========================================================
    # SKILL
    # ========================================================

    if analysis_type == "skill":

        return (
            "### 📊 Skill Gap Analysis\n\n"
            + str(
                results.get(
                    "skill_gap",
                    "No skill-gap information available.",
                )
            )
        )

    # ========================================================
    # LEARNING
    # ========================================================

    if analysis_type == "learning":

        return (
            "### 📚 Skills & Learning Roadmap\n\n"
            + str(
                results.get(
                    "roadmap",
                    "No learning roadmap available.",
                )
            )
        )

    # ========================================================
    # INTERVIEW
    # ========================================================

    if analysis_type == "interview":

        return (
            "### 🎤 Interview Preparation\n\n"
            + str(
                results.get(
                    "interview",
                    "No interview information available.",
                )
            )
        )

    # ========================================================
    # PLACEMENT
    # ========================================================

    if analysis_type == "placement":

        return (
            "### 🎯 Placement Readiness\n\n"
            + str(
                results.get(
                    "decision",
                    "No placement decision available.",
                )
            )
        )

    # ========================================================
    # CAREER
    # ========================================================

    if analysis_type == "career":

        return (
            "### 🎯 Career Guidance\n\n"
            + str(
                results.get(
                    "decision",
                    "No career recommendation available.",
                )
            )
        )

    # ========================================================
    # DEFAULT
    # ========================================================

    return (
        "### 🤖 Career Analysis\n\n"
        + str(
            results.get(
                "decision",
                "No analysis available.",
            )
        )
    )

# ============================================================
# EXTRACT ROLE FROM QUESTION
# ============================================================

def extract_role_from_question(question):
    q = (question or "").lower().strip()

    role_aliases = {
        "data analyst": "Data Analyst",
        "business analyst": "Business Analyst",
        "data scientist": "Data Scientist",
        "software engineer": "Software Engineer",
        "web developer": "Web Developer",
        "ai/ml engineer": "AI/ML Engineer",
        "cybersecurity analyst": "Cybersecurity Analyst",
        "cloud engineer": "Cloud Engineer",
    }

    for search_text, display_role in role_aliases.items():
        if search_text in q:
            return display_role

    return ""


# ============================================================
# RUN AI ANALYSIS
# ============================================================

def run_analysis(
    question,
    analysis_type,
):

    student = st.session_state.get(
        "student",
        {},
    )

    # ========================================================
    # PROFILE CHECK
    # ========================================================

    if not student:

        return """
### 👤 Let's create your profile

I need some basic information before giving personalized recommendations.

You can provide:

Name: Sampath
Branch: CSD
Year: 3-1
CGPA: 7.88
Skills: Python, SQL
Target Role: Data Analyst

You can also use any profession and any skills.
"""

    # ========================================================
    # READINESS INFO GATE
    #
    # A placement/career readiness verdict based on ONLY skills
    # + CGPA is shallow. Before giving one, require at least
    # one of projects/experience/certifications -- or an
    # explicit "I have none of these yet" from the student.
    # ========================================================

    if (
        analysis_type in ("placement", "career", "general")
        and not has_sufficient_readiness_info(student)
    ):

        return """
### 🤔 I need a bit more to give you an accurate answer

Skills and CGPA alone aren't enough for a genuine placement
readiness assessment — a real evaluation also looks at your
**projects**, **experience**, and **certifications**.

Please share any of these:

```
Projects: Built a sales dashboard using Python and Power BI
Experience: 2-month internship as a Data Analyst at XYZ
Certifications: Google Data Analytics Certificate
```

If you genuinely don't have any of these yet, just reply:

**"I have no projects or experience yet"**

...and I'll assess you based on your current skills alone.
"""

    try:

        name = student.get(
            "name",
            "",
        )

        branch = student.get(
            "branch",
            "",
        )

        year = student.get(
            "year",
            "",
        )

        cgpa = student.get(
            "cgpa",
            "",
        )

        skills = student.get(
            "skills",
            "",
        )
        saved_job_role = student.get(
            "job_role",
            "",
        )

        question_job_role = extract_role_from_question(question)

        job_role = question_job_role or saved_job_role

        if not job_role:
            job_role = "General Career Development" 
        print("Detected intent:", analysis_type)
        print("Detected target role:", job_role)

        # ====================================================
        # DEBUG
        # ====================================================

        print(
            "\n========== CHATBOT REQUEST =========="
        )

        print(
            "Name:",
            name,
        )

        print(
            "Branch:",
            branch,
        )

        print(
            "Year:",
            year,
        )

        print(
            "CGPA:",
            cgpa,
        )

        print(
            "Skills:",
            skills,
        )

        print(
            "Target Role:",
            job_role,
        )

        print(
            "Analysis Type:",
            analysis_type,
        )

        print(
            "Question:",
            question,
        )

        print(
            "=====================================\n"
        )

        # ====================================================
        # ENGINE
        #
        # analysis_type is passed straight through as
        # request_type, so the engine does NOT re-classify the
        # question with a different (and possibly disagreeing)
        # set of rules.
        # ====================================================

        engine = CoordinationEngine()

        # Short-term conversation memory: give the agents the
        # last few chat turns so follow-up questions like
        # "explain that more" or "what about the second one"
        # resolve correctly. Excludes the current question,
        # which is already passed separately.
        chat_history = get_recent_history_text(max_messages=6)

        results = engine.run(
            name,
            branch,
            year,
            cgpa,
            skills,
            job_role,
            question,
            request_type=analysis_type,
            chat_history=chat_history,
            projects=student.get("projects", "Not provided"),
            experience=student.get("experience", "Not provided"),
            certifications=student.get("certifications", "Not provided"),
        )

        # ====================================================
        # SAFETY
        # ====================================================

        if results is None:

            results = {}

        if not isinstance(
            results,
            dict,
        ):

            results = {
                "decision": str(results)
            }

        # ====================================================
        # SAVE RESULTS
        # ====================================================

        st.session_state["results"] = results

        # ====================================================
        # DEBUG RESULTS
        # ====================================================

        print(
            "========== ENGINE RESULTS =========="
        )

        print(
            "Result keys:",
            list(results.keys()),
        )

        if analysis_type == "company":

            print(
                "Companies:",
                results.get("companies"),
            )

            print(
                "Jobs:",
                results.get("jobs"),
            )

        print(
            "====================================\n"
        )

        # ====================================================
        # RETURN
        # ====================================================

        return format_analysis_result(
            results,
            analysis_type,
        )

    except Exception as e:

        import traceback

        print(
            "\n========== AI ERROR =========="
        )

        print(
            "Error:",
            e,
        )

        traceback.print_exc()

        print(
            "==============================\n"
        )

        if is_rate_limit_error(str(e)):

            return (
                "⏳ **You're sending requests faster than the AI "
                "provider allows.**\n\n"
                "The system already retries automatically a few "
                "times, but the rate limit was still hit. Please "
                "wait about 15–20 seconds and try again.\n\n"
                "If this happens often, the account's Groq usage "
                "tier may need to be upgraded "
                "(see console.groq.com/settings/billing)."
            )

        return (
            "⚠️ **AI processing failed.**\n\n"
            f"Technical error: `{str(e)}`\n\n"
            "Please check the terminal for the complete error."
        )


# ============================================================
# REPORTS PAGE
# ============================================================

def show_reports():

    st.title("📄 Reports")

    results = st.session_state.get(
        "results",
        None,
    )

    student = st.session_state.get(
        "student",
        {},
    )

    if not results:

        st.info(
            "Run an AI analysis first to generate a placement report."
        )

        return

    student_name = student.get(
        "name",
        "Student",
    )

    st.subheader(
        "Placement Analysis Results"
    )

    # ========================================================
    # RESULT SUMMARY
    # ========================================================

    jobs = results.get(
        "jobs",
        [],
    )

    if isinstance(
        jobs,
        (list, dict),
    ):

        jobs_count = len(jobs)

    elif jobs:

        jobs_count = 1

    else:

        jobs_count = 0

    col1, col2, col3 = st.columns(3)

    with col1:

        st.metric(
            "Jobs Found",
            jobs_count,
        )

    with col2:

        st.metric(
            "Skill Gap",
            "Available"
            if results.get("skill_gap")
            else "Not Available",
        )

    with col3:

        st.metric(
            "Decision",
            "Available"
            if results.get("decision")
            else "Not Available",
        )

    st.divider()

    # ========================================================
    # REPORT SECTIONS
    # ========================================================

    with st.expander(
        "👤 Student Profile",
        expanded=True,
    ):

        st.write(
            results.get(
                "profile",
                student,
            )
        )

    with st.expander(
        "📊 Skill Gap Analysis"
    ):

        st.write(
            results.get(
                "skill_gap",
                "No data available.",
            )
        )

    with st.expander(
        "🏢 Company Recommendations"
    ):

        company_data = results.get(
            "companies",
            "",
        )

        if company_data:

            st.write(company_data)

        else:

            st.info(
                "No company recommendation data available."
            )

    with st.expander(
        "💼 Job Opportunities"
    ):

        st.write(
            results.get(
                "jobs",
                "No job results available.",
            )
        )

    with st.expander(
        "📚 Learning Roadmap"
    ):

        st.write(
            results.get(
                "roadmap",
                "No data available.",
            )
        )

    with st.expander(
        "🎤 Interview Preparation"
    ):

        st.write(
            results.get(
                "interview",
                "No data available.",
            )
        )

    with st.expander(
        "🎯 Placement Decision"
    ):

        st.write(
            results.get(
                "decision",
                "No data available.",
            )
        )

    st.divider()

    # ========================================================
    # PDF GENERATION
    # ========================================================

    st.subheader(
        "📥 Generate Placement Report"
    )

    BASE_DIR = Path(__file__).resolve().parent.parent

    reports_dir = BASE_DIR / "reports"

    reports_dir.mkdir(
        parents=True,
        exist_ok=True,
    )


    safe_name = re.sub(
        r"[^A-Za-z0-9_-]+",
        "_",
        str(student_name),
    ).strip("_")

    if not safe_name:

        safe_name = "Student"

    report_path = (
        reports_dir
        / f"{safe_name}_placement_report.pdf"
    )

    if st.button(
        "📄 Generate PDF Report",
        use_container_width=True,
    ):

        try:

            generated_path = generate_pdf_report(
                results=results,
                student_name=student_name,
                output_path=report_path,
            )

            st.success(
                "✅ Placement report generated successfully."
            )

            with open(
                generated_path,
                "rb",
            ) as pdf_file:

                st.download_button(
                    label="⬇️ Download PDF Report",
                    data=pdf_file,
                    file_name=Path(
                        generated_path
                    ).name,
                    mime="application/pdf",
                    use_container_width=True,
                )

        except Exception as error:

            st.error(
                f"❌ Could not generate PDF report: {error}"
            )


# ============================================================
# APPLICATION STATE
# ============================================================

if "logged_in" not in st.session_state:

    st.session_state.logged_in = False


if "username" not in st.session_state:

    st.session_state.username = ""


if "student" not in st.session_state:

    if st.session_state.username:

        st.session_state.student = (
            load_student_profile(
                st.session_state.username
            ) or {}
        )

    else:

        st.session_state.student = {}



initialize_chat_state()


# ============================================================
# LOGIN / MAIN APP ROUTING
# ============================================================

if not st.session_state.logged_in:

    login_page()

else:

    page = show_sidebar()

    if page == "🤖 AI Career Assistant":

        show_chat()

    elif page == "📊 Dashboard":

        show_dashboard()

    elif page == "👤 Student Profile":

        show_profile()

    elif page == "⚡ Auto Workflow":

        show_auto_workflow()

    elif page == "📈 Skill Gap Analysis":

        show_analysis_page(
            "📈 Skill Gap Analysis",
            "skill",
        )

    elif page == "🏢 Company Recommendation":

        show_analysis_page(
            "🏢 Company Recommendation",
            "company",
        )

    elif page == "📚 Learning Roadmap":

        show_analysis_page(
            "📚 Learning Roadmap",
            "learning",
        )

    elif page == "🎤 Interview Preparation":

        show_analysis_page(
            "🎤 Interview Preparation",
            "interview",
        )

    elif page == "🎯 Placement Decision":

        show_analysis_page(
            "🎯 Placement Decision",
            "placement",
        )

    elif page == "📄 Reports":

        show_reports()