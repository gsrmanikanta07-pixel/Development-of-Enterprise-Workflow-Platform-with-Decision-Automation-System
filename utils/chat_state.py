# ============================================================
# UTILS / CHAT STATE
# ============================================================
# Cleaned pure-Python chat state and intent classification logic.
# All Streamlit session_state dependencies have been removed.


def initialize_chat_state(messages_list=None):
    """Ensure messages_list is a valid list."""
    if messages_list is None:
        return []
    return messages_list


def add_message(messages_list, role, content):
    """Add a message to an existing list of chat messages."""
    if messages_list is None:
        messages_list = []

    messages_list.append({
        "role": role,
        "content": content,
    })
    return messages_list


# ============================================================
# SHORT-TERM CONVERSATION MEMORY
# ============================================================

def get_recent_history_text(messages_list=None, max_messages=6, max_chars_per_message=400):
    """
    Return the last `max_messages` chat turns from a provided list of messages
    as a single formatted string, oldest first, newest last.
    """
    messages = initialize_chat_state(messages_list)

    if not messages:
        return ""

    recent = messages[-max_messages:]
    lines = []

    for message in recent:
        role = message.get("role", "user")
        content = str(message.get("content", "")).strip()

        if not content:
            continue

        if len(content) > max_chars_per_message:
            content = content[:max_chars_per_message].rstrip() + "..."

        speaker = "Student" if role == "user" else "Assistant"
        lines.append(f"{speaker}: {content}")

    return "\n".join(lines)


# ============================================================
# SHARED INTENT CLASSIFIER
# ============================================================

INTERVIEW_PHRASES = [
    "interview",
    "interviews",
    "interview preparation",
    "interview prep",
    "prepare for interview",
    "prepare for interviews",
    "hr round",
    "technical round",
    "mock interview",
    "interview questions",
    "how should i prepare",
]

PLACEMENT_PHRASES = [
    "placement",
    "placements",
    "placement ready",
    "placement readiness",
    "am i ready",
    "am i placement ready",
    "am i eligible",
    "eligible for",
    "eligibility",
    "chance of getting",
    "my chances",
    "can i get placed",
]

SKILL_GAP_PHRASES = [
    "skill gap",
    "skill gaps",
    "missing skill",
    "missing skills",
    "skills am i missing",
    "skills i am missing",
    "what skills am i missing",
    "what skills are missing",
    "skills needed",
    "skills required",
    "required skills",
    "weak skills",
    "weaknesses",
]

LEARNING_PHRASES = [
    "which skills should i learn",
    "what skills should i learn",
    "what skills do i need",
    "which skills do i need",
    "skills should i learn",
    "skills do i need",
    "what should i learn",
    "what do i need to learn",
    "how should i learn",
    "what should i study",
    "what do i study",
    "learning roadmap",
    "learning plan",
    "learning path",
    "roadmap",
    "improve my skills",
    "how can i improve",
    "what technologies should i learn",
    "which technologies should i learn",
    "technologies should i learn",
    "steps to become",
    "where should i start",
    "course",
    "courses",
]

STRONG_COMPANY_PHRASES = [
    "what companies match my profile",
    "which companies match my profile",
    "companies match my profile",
    "company match my profile",
    "what companies match me",
    "which companies match me",
    "what companies suit my profile",
    "which companies suit my profile",
    "what companies are suitable for me",
    "which companies are suitable for me",
    "what companies should i apply to",
    "which companies should i apply to",
    "what jobs match my profile",
    "which jobs match my profile",
    "what jobs suit my profile",
    "which jobs suit my profile",
    "find companies for me",
    "find jobs for me",
    "company recommendations",
    "company recommendation",
    "job recommendations",
    "job recommendation",
    "companies for my role",
    "jobs for my role",
]

CAREER_PHRASES = [
    "career",
    "career path",
    "career advice",
    "career options",
    "career guidance",
    "which career",
    "what career",
    "profession",
    "developer",
    "software engineer",
    "become a software engineer",
]

WEAK_COMPANY_WORDS = [
    "company",
    "companies",
    "job",
    "jobs",
    "employer",
    "employers",
    "hiring",
    "hire",
    "vacancy",
    "vacancies",
    "opportunities",
    "apply",
    "tcs",
    "infosys",
    "wipro",
    "accenture",
]


def classify_question(question):
    """
    Classify a free-text question into one analysis_type.
    """
    q = (question or "").lower().strip()

    if not q:
        return "general"

    if any(phrase in q for phrase in INTERVIEW_PHRASES):
        return "interview"

    if any(phrase in q for phrase in PLACEMENT_PHRASES):
        return "placement"

    if any(phrase in q for phrase in SKILL_GAP_PHRASES):
        return "skill"

    if any(phrase in q for phrase in LEARNING_PHRASES):
        return "learning"

    if any(phrase in q for phrase in STRONG_COMPANY_PHRASES):
        return "company"

    if any(phrase in q for phrase in CAREER_PHRASES):
        return "career"

    if any(word in q for word in WEAK_COMPANY_WORDS):
        return "company"

    return "general"