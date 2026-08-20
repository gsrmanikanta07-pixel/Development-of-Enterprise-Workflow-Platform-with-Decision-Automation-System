"""
Chainlit Enterprise Application Entry Point with Password Authentication.
Native Gemini-style Left Sidebar Thread History with User Profile Isolation.
"""

import io
import os
import tempfile
from datetime import datetime
from typing import Optional, List
import chainlit as cl
from chainlit.data.sql_alchemy import SQLAlchemyDataLayer
from langchain_core.messages import HumanMessage, AIMessage
from pypdf import PdfReader

from langgraph_orchestrator import create_workflow
from utils.student_store import (
    save_student_profile,
    load_student_profile,
    load_credentials,
    register_new_user,
    hash_password,
    save_chat_history,
    load_chat_history
)
from tools.agent_tools import engine  # shared CoordinationEngine instance
from reports.pdf_report import generate_pdf_report
from utils.scoring import compute_category_scores, compute_overall_score, extract_readiness_score
from utils.charts import build_radar_chart, build_readiness_gauge
from agents.mock_interview_agent.mock_interview_agent import MockInterviewAgent
from tools.code_sandbox import run_python_code
from tools.complexity_analyzer import estimate_complexity, format_complexity_report
from tools.github_audit import audit_github_profile, cross_check_skills
from tools.voice import synthesize_speech, assemble_wav_from_chunks, transcribe_audio
from init_chainlit_db import ensure_chainlit_schema

# Self-healing: guarantees chainlit.db always has the schema
# SQLAlchemyDataLayer needs, on every startup, in whatever folder
# this file happens to be run from. Safe to call every time -
# CREATE TABLE IF NOT EXISTS never touches existing data, so this
# never wipes real users/threads, it only fills in missing tables.
_chainlit_db_path = ensure_chainlit_schema()
print(f"[app.py] chainlit.db schema verified at: {_chainlit_db_path}")

orchestrator_graph = create_workflow()
mock_interview_agent = MockInterviewAgent()

TOTAL_MOCK_QUESTIONS = 5


# ============================================================
# 0. NATIVE SIDEBAR DATA PERSISTENCE LAYER (GEMINI STYLE)
# ============================================================
@cl.data_layer
def get_data_layer():
    """
    Renders the exact native left sidebar drawer with recent threads.
    """
    return SQLAlchemyDataLayer(conninfo="sqlite+aiosqlite:///chainlit.db")


def _format_skills(skills_data) -> List[str]:
    """Ensures skills_data is returned as a clean list of strings."""
    if isinstance(skills_data, list):
        clean_list = []
        for item in skills_data:
            if isinstance(item, str):
                clean_list.extend([s.strip() for s in item.split(",") if s.strip()])
        return clean_list if clean_list else ["Python", "Java", "SQL"]

    if isinstance(skills_data, str):
        return [s.strip() for s in skills_data.split(",") if s.strip()]

    return ["Python", "Java", "SQL"]


# ============================================================
# 1. STARTER PROMPT BUTTONS
# ============================================================
@cl.set_starters
async def set_starters():
    return [
        cl.Starter(
            label="📊 Skill Gap Analysis",
            message="Analyze my missing skills for my target job role.",
        ),
        cl.Starter(
            label="🏢 Company Match Finder",
            message="Which top companies match my CGPA, branch, and skill set?",
        ),
        cl.Starter(
            label="🎯 Placement Readiness Score",
            message="Evaluate my overall placement readiness and give me a score.",
        ),
        cl.Starter(
            label="🗺️ 30-Day Learning Roadmap",
            message="Generate a 30-day step-by-step learning roadmap to prepare for placements.",
        ),
        cl.Starter(
            label="🎤 Start Mock Interview",
            message="Start mock interview",
        ),
    ]


# ============================================================
# 2. LOGIN / AUTHENTICATION CALLBACK
# ============================================================
@cl.password_auth_callback
def auth_callback(username: str, password: str) -> Optional[cl.User]:
    user_key = username.lower().strip()
    creds = load_credentials()

    valid_seed_users = {
        "admin": hash_password("admin123"),
        "karthik": hash_password("karthik123"),
        "sampath": hash_password("sampath123"),
        "student": hash_password("student123")
    }

    input_hash = hash_password(password)

    if user_key in valid_seed_users and input_hash == valid_seed_users[user_key]:
        return cl.User(
            identifier=user_key,
            metadata={"role": "student", "name": username.capitalize()}
        )

    if user_key in creds:
        if creds[user_key] == input_hash:
            return cl.User(
                identifier=user_key,
                metadata={"role": "student", "name": username.capitalize()}
            )
        return None

    if len(user_key) >= 3 and len(password) >= 4:
        register_new_user(user_key, password)
        return cl.User(
            identifier=user_key,
            metadata={"role": "student", "name": username.capitalize()}
        )

    return None


# ============================================================
# 3. CHAT START & ONBOARDING
# ============================================================
@cl.on_chat_start
async def on_chat_start():
    current_user = cl.user_session.get("user")
    username = current_user.identifier if current_user else "default_user"

    cl.user_session.set("username", username)
    cl.user_session.set("chat_history", [])
    cl.user_session.set("mock_interview", None)  # active interview state, if any

    existing_profile = load_student_profile(username)

    if existing_profile and existing_profile.get("skills"):
        skills_list = _format_skills(existing_profile.get("skills"))
        skills_str = ", ".join(skills_list)
        role_str = existing_profile.get("target_role", existing_profile.get("job_role", "Software Engineer"))
        cgpa_str = existing_profile.get("cgpa", "N/A")

        await cl.Message(
            content=(
                f"Welcome back, **{username.capitalize()}**! 👋\n\n"
                f"**Loaded Student Profile:**\n"
                f"- **Target Role:** {role_str}\n"
                f"- **Skills:** {skills_str}\n"
                f"- **CGPA:** {cgpa_str}\n\n"
                f"Ask me about your **skill gaps**, **company matches**, **learning roadmap**, or **placement readiness**!"
            )
        ).send()
        return

    # Multi-Modal Onboarding for new users
    files = await cl.AskFileMessage(
        content=f"Welcome **{username.capitalize()}**! Please upload your Resume (PDF) to set up your placement profile.",
        accept=["application/pdf"],
        max_size_mb=10,
        timeout=60
    ).send()

    extracted_text = ""
    if files:
        file = files[0]
        await cl.Message(content=f"📄 Extracting content from `{file.name}`...").send()

        try:
            reader = PdfReader(file.path)
            for page in reader.pages:
                extracted_text += (page.extract_text() or "") + "\n"
        except Exception as e:
            print("PDF Extraction Error:", e)

    extracted_profile = {
        "name": username.capitalize(),
        "branch": "CSE",
        "year": "3rd Year",
        "cgpa": 8.5,
        "skills": ["Python", "Java", "SQL"],
        "target_role": "Software Engineer",
        "job_role": "Software Engineer",
        "projects": "Enterprise Workflow System",
        "experience": "Not provided",
        "certifications": "Not provided",
        "resume_summary": extracted_text[:1500] if extracted_text else "Not provided"
    }

    save_student_profile(username, extracted_profile)

    await cl.Message(
        content=(
            f"**Profile Saved for {username.capitalize()}!**\n"
            f"- **Skills:** {', '.join(extracted_profile['skills'])}\n"
            f"- **Target Role:** {extracted_profile['target_role']}\n\n"
            f"How can I assist you with your campus placement preparation today?"
        )
    ).send()


# ============================================================
# 3b. MOCK INTERVIEW STATE MACHINE
# ============================================================
async def send_spoken_question(content: str, question_text: str):
    """
    Sends a chat message and, if speech synthesis succeeds, attaches
    an auto-playing audio version of just the question text (not the
    surrounding markdown/instructions). Falls back to text-only
    silently if TTS fails - never blocks the interview flow.
    """
    audio_path = synthesize_speech(question_text)
    elements = [cl.Audio(name="question.mp3", path=audio_path, auto_play=True)] if audio_path else []
    await cl.Message(content=content, elements=elements).send()


async def start_mock_interview(username):
    profile = load_student_profile(username)
    role = profile.get("target_role", profile.get("job_role", "Software Engineer"))
    skills = ", ".join(_format_skills(profile.get("skills")))

    state = {
        "role": role,
        "skills": skills,
        "question_number": 1,
        "asked_questions": [],
        "current_question": None,
        "transcript": []  # list of {"question", "answer", "feedback"}
    }

    question = mock_interview_agent.next_question(
        role, skills, state["asked_questions"], 1, TOTAL_MOCK_QUESTIONS
    )
    state["current_question"] = question
    state["asked_questions"].append(question)
    cl.user_session.set("mock_interview", state)

    await send_spoken_question(
        content=(
            f"🎤 **Mock Interview Started — Target Role: {role}**\n\n"
            f"I'll ask you {TOTAL_MOCK_QUESTIONS} questions, one at a time. "
            f"Answer naturally (type or use the mic); for behavioral questions, try to use "
            f"the STAR method (Situation, Task, Action, Result). Say **'end interview'** anytime "
            f"to stop early.\n\n"
            f"**Question 1 of {TOTAL_MOCK_QUESTIONS}:**\n{question}"
        ),
        question_text=question,
    )


async def handle_mock_interview_turn(username, answer_text):
    state = cl.user_session.get("mock_interview")

    if answer_text.strip().lower() in ("end interview", "stop interview", "quit interview"):
        cl.user_session.set("mock_interview", None)
        await cl.Message(content="Interview ended early. Say **'start mock interview'** anytime to try again.").send()
        return

    feedback = mock_interview_agent.evaluate_answer(state["role"], state["current_question"], answer_text)
    state["transcript"].append({
        "question": state["current_question"],
        "answer": answer_text,
        "feedback": feedback
    })

    await send_spoken_question(content=feedback, question_text=feedback)

    if state["question_number"] >= TOTAL_MOCK_QUESTIONS:
        transcript_text = "\n\n".join(
            f"Q{i+1}: {t['question']}\n{t['feedback']}"
            for i, t in enumerate(state["transcript"])
        )
        summary = mock_interview_agent.summarize(state["role"], TOTAL_MOCK_QUESTIONS, transcript_text)
        cl.user_session.set("mock_interview", None)
        await send_spoken_question(content=summary, question_text=summary)
        return

    state["question_number"] += 1
    next_q = mock_interview_agent.next_question(
        state["role"], state["skills"], state["asked_questions"],
        state["question_number"], TOTAL_MOCK_QUESTIONS
    )
    state["current_question"] = next_q
    state["asked_questions"].append(next_q)
    cl.user_session.set("mock_interview", state)

    await send_spoken_question(
        content=f"**Question {state['question_number']} of {TOTAL_MOCK_QUESTIONS}:**\n{next_q}",
        question_text=next_q,
    )


# ============================================================
# 4. MESSAGE EXECUTION & THREAD PERSISTENCE
# ============================================================
async def process_user_text(username: str, text_content: str):
    """
    Core message-handling logic, shared by both typed messages
    (@cl.on_message) and transcribed voice input (@cl.on_audio_end),
    so speaking an answer behaves identically to typing it.
    """
    chat_history = cl.user_session.get("chat_history", [])

    # ------------------------------------------------------------
    # ROUTE 1: active mock interview takes priority over everything
    # ------------------------------------------------------------
    if cl.user_session.get("mock_interview") is not None:
        await handle_mock_interview_turn(username, text_content)
        return

    lower_msg = text_content.lower().strip()

    if lower_msg in ("start mock interview", "begin mock interview", "practice interview", "mock interview"):
        await start_mock_interview(username)
        return

    # ------------------------------------------------------------
    # ROUTE 2: code execution sandbox
    # Trigger phrase + a fenced code block in the same message.
    # ------------------------------------------------------------
    if ("run this code" in lower_msg or "execute this code" in lower_msg
            or "run my code" in lower_msg) and "```" in text_content:
        code_block = text_content.split("```")[1]
        # Strip an optional language tag on the first line (e.g. "python\n...")
        if code_block.split("\n", 1)[0].strip().lower() in ("python", "py"):
            code_block = code_block.split("\n", 1)[1] if "\n" in code_block else ""

        result = run_python_code(code_block)
        complexity = estimate_complexity(code_block)
        complexity_report = format_complexity_report(complexity)
        await cl.Message(content=f"{result}\n\n---\n\n{complexity_report}").send()
        return

    # ------------------------------------------------------------
    # ROUTE 3: GitHub portfolio audit
    # e.g. "audit my github github.com/username" or "audit github username"
    # ------------------------------------------------------------
    if "github" in lower_msg and ("audit" in lower_msg or "portfolio" in lower_msg or "review" in lower_msg):
        import re
        gh_match = re.search(r"github\.com/([A-Za-z0-9\-_.]+)", text_content)
        if not gh_match:
            gh_match = re.search(r"github\s+(?:profile\s+)?(?:user\s+)?([A-Za-z0-9\-_.]+)\s*$", lower_msg)
        gh_username = gh_match.group(1) if gh_match else None

        if not gh_username:
            await cl.Message(
                content="Please share your GitHub username or profile URL, e.g. "
                        "`audit my github https://github.com/yourusername`."
            ).send()
            return

        progress = cl.Message(content=f"🔍 Auditing GitHub profile `{gh_username}`...")
        await progress.send()
        result = audit_github_profile(gh_username)

        profile = load_student_profile(username)
        claimed_skills = _format_skills(profile.get("skills"))
        if claimed_skills:
            skill_report = cross_check_skills(gh_username, claimed_skills)
            result = f"{result}\n\n---\n\n{skill_report}"

        progress.content = result
        await progress.update()
        return

    # ------------------------------------------------------------
    # ROUTE 4: normal orchestrator (skill gap, companies, roadmap, etc.)
    # ------------------------------------------------------------
    chat_history.append(HumanMessage(content=text_content))

    msg_out = cl.Message(content="")
    await msg_out.send()

    async for event in orchestrator_graph.astream({"messages": chat_history, "username": username}):
        for node, values in event.items():
            if "messages" in values:
                last_msg = values["messages"][-1]
                if isinstance(last_msg, AIMessage) and last_msg.content:
                    await msg_out.stream_token(last_msg.content)
                    chat_history.append(last_msg)

    cl.user_session.set("chat_history", chat_history)
    save_chat_history(username, chat_history)

    # ============================================================
    # VISUAL DASHBOARD: radar chart + readiness gauge
    #
    # Triggered by keywords in either the user's question or the
    # assistant's own answer, so it fires whether the user says
    # "skill gap" or the tool response happens to discuss it.
    # Scores are computed deterministically (utils/scoring.py),
    # not parsed from free text, except the gauge which prefers the
    # decision_agent's own reasoned score when present in the reply.
    # ============================================================
    lower_question = text_content.lower()
    lower_response = (msg_out.content or "").lower()

    wants_radar = any(kw in lower_question or kw in lower_response
                       for kw in ["skill gap", "skills", "radar"])
    wants_gauge = any(kw in lower_question or kw in lower_response
                       for kw in ["readiness", "placement score", "how ready"])

    if wants_radar or wants_gauge:
        profile = load_student_profile(username)
        skills_list = _format_skills(profile.get("skills"))
        job_role = profile.get("target_role", profile.get("job_role", "Software Engineer"))
        category_scores = compute_category_scores(skills_list, job_role)

        chart_elements = []
        if wants_radar:
            radar_fig = build_radar_chart(category_scores, job_role)
            chart_elements.append(cl.Plotly(name="skill_radar", figure=radar_fig, display="inline"))

        if wants_gauge:
            fallback_score = compute_overall_score(category_scores)
            readiness_score = extract_readiness_score(msg_out.content, fallback=fallback_score)
            gauge_fig = build_readiness_gauge(readiness_score)
            chart_elements.append(cl.Plotly(name="readiness_gauge", figure=gauge_fig, display="inline"))

        if chart_elements:
            await cl.Message(content="📊 **Visual Breakdown:**", elements=chart_elements).send()

    # Generate a full PDF audit report when requested
    if "report" in text_content.lower() or "readiness" in text_content.lower():
        profile = load_student_profile(username)
        skills_list = _format_skills(profile.get("skills"))
        job_role = profile.get("target_role", profile.get("job_role", "Software Engineer"))

        progress_msg = cl.Message(content="⏳ Running full 7-agent analysis for your PDF report...")
        await progress_msg.send()

        def on_step(step_number, total_steps, label, status):
            # Chainlit callbacks from sync code can't be awaited here;
            # this keeps the console log useful while the PDF builds.
            print(f"[Report {step_number}/{total_steps}] {label}: {status}")

        results = engine.run_full_workflow(
            name=profile.get("name", username.capitalize()),
            branch=profile.get("branch", "CSE"),
            year=profile.get("year", "3rd Year"),
            cgpa=profile.get("cgpa", "N/A"),
            skills=skills_list,
            job_role=job_role,
            question="Full placement readiness audit",
            projects=profile.get("projects", "Not provided"),
            experience=profile.get("experience", "Not provided"),
            certifications=profile.get("certifications", "Not provided"),
            on_step=on_step
        )

        output_path = os.path.join(
            tempfile.gettempdir(), f"{username}_placement_report.pdf"
        )
        generate_pdf_report(
            results,
            student_name=profile.get("name", username.capitalize()),
            output_path=output_path
        )

        report_file = cl.File(
            name=f"{username}_placement_audit.pdf",
            path=output_path,
            display="inline"
        )

        progress_msg.content = "✅ **Your Placement Readiness Audit Report is ready:**"
        progress_msg.elements = [report_file]
        await progress_msg.update()


@cl.on_message
async def on_message(message: cl.Message):
    username = cl.user_session.get("username")
    await process_user_text(username, message.content)


# ============================================================
# 4b. VOICE INPUT (mock interview mic)
#
# Chainlit 2.11.1 audio API: on_audio_start must return True to
# enable the mic button in the UI; on_audio_chunk receives raw PCM
# bytes per chunk (no parameters on on_audio_end - chunks must be
# accumulated in session state). Sample rate is fixed at 24000Hz
# under the hood regardless of config.toml (confirmed via Chainlit
# GitHub issue #2569), so that's hardcoded here rather than trusting
# a configurable value.
# ============================================================

@cl.on_audio_start
async def on_audio_start():
    cl.user_session.set("audio_chunks", [])
    return True


@cl.on_audio_chunk
async def on_audio_chunk(chunk: cl.InputAudioChunk):
    chunks = cl.user_session.get("audio_chunks", [])
    chunks.append(chunk.data)
    cl.user_session.set("audio_chunks", chunks)


@cl.on_audio_end
async def on_audio_end():
    chunks = cl.user_session.get("audio_chunks", [])
    cl.user_session.set("audio_chunks", [])

    if not chunks:
        return

    wav_bytes = assemble_wav_from_chunks(chunks, sample_rate=24000)
    transcribed_text = transcribe_audio(wav_bytes)

    if not transcribed_text:
        await cl.Message(
            content="🎤 Sorry, I couldn't understand that clearly. Please try again, or just type your answer instead."
        ).send()
        return

    # Show the transcription so the student can see what was heard
    # (transparency + lets them catch mis-transcriptions immediately)
    await cl.Message(content=f"🎤 *(heard)*: {transcribed_text}", author="You").send()

    username = cl.user_session.get("username")
    await process_user_text(username, transcribed_text)