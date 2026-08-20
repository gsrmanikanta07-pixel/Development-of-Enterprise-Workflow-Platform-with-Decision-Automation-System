# Development of Enterprise Workflow Platform with Decision Automation System

## 📌 Project Overview

The **Development of Enterprise Workflow Platform with Decision Automation System** is an AI-powered web application designed to support students throughout the campus placement process.

The platform analyzes a student's profile, skills, academic information, projects, experience, and career goals to provide personalized:

- Skill gap analysis
- Company recommendations
- Learning roadmaps
- Interview preparation
- Placement readiness analysis
- Career guidance
- Job opportunity matching
- Automated career workflow
- AI-powered career assistance

The system also allows students to create their own account and maintain a persistent student profile that can be reused across future sessions.

---

## 🎯 Problem Statement

Students often struggle to understand:

- Which skills they currently have
- Which skills are required for their target role
- What skills they should learn next
- Which companies or jobs match their profile
- How to prepare for interviews
- Whether they are ready for placements

Recruiters also need efficient ways to evaluate candidates based on their skills, academic information, and overall placement readiness.

This project provides a centralized AI-powered platform to automate and simplify these processes.

---

## 👥 Who Will Use the System?

### Students

Students are the primary users of the platform.

They can:

- Create their own account
- Create and update their profile
- Store academic information
- Add technical/professional skills
- Add projects
- Add internships or work experience
- Add certifications
- Specify their target job role
- Analyze their skill gaps
- Find suitable companies and jobs
- Generate learning roadmaps
- Prepare for interviews
- Check placement readiness
- Chat with the AI Career Assistant

### Placement Cells / Administrators

The system can support placement teams by providing structured student analysis and placement-related reports.

### Recruiters

The platform can assist recruiters with candidate analysis and profile-based matching.

---

## 🏗️ System Architecture

The application follows an agent-based workflow architecture.

```text
                    ┌──────────────────────┐
                    │   Student / User     │
                    └──────────┬───────────┘
                               │
                               ▼
                    ┌──────────────────────┐
                    │   Chainlit UI        │
                    │   Placement Portal   │
                    └──────────┬───────────┘
                               │
                               ▼
                    ┌──────────────────────┐
                    │ Coordination Engine  │
                    └──────────┬───────────┘
                               │
          ┌────────────────────┼────────────────────┐
          │                    │                    │
          ▼                    ▼                    ▼
   Profile Agent        Skill Gap Agent      Company Agent
          │                    │                    │
          ▼                    ▼                    ▼
   Learning Agent       Interview Agent      Decision Agent
                               │
                               ▼
                    ┌──────────────────────┐
                    │ Results / Reports    │
                    └──────────────────────┘
```

A separate FastAPI service (`api.py`) exposes the same agents over
REST for non-chat integrations, and includes a monitoring dashboard.

---

## 🗂️ Module Coverage

| Module (project spec) | Implemented as |
|---|---|
| 1. Agent Environment Setup & Foundation | `agents/`, `coordination_engine.py`, `langgraph_orchestrator.py`, `.chainlit/`, `app.py` (chat/testing interface) |
| 2. Tool Integration & Action Execution | `tools/` (code_sandbox, job_search_tool, github_audit, company_rag, complexity_analyzer, voice), `utils/llm_retry.py` for error handling |
| 3. Agent Coordination & Memory Management | `agents/profile_agent`, `skill_gap_agent`, `company_agent`, `learning_agent`, `interview_agent`, `mock_interview_agent`, `decision_agent`; short-term memory in `utils/chat_state.py`, long-term in `utils/student_store.py` and `history/history_manager.py` |
| 4. Workflow Automation & Decision Intelligence | `coordination_engine.py` (orchestration logic), `agents/decision_agent`, `utils/scoring.py` |
| 5. Enterprise API, Dashboard & Deployment | `api.py` (REST endpoints + `/api/v1/dashboard`), `Dockerfile`, `docker-compose.yml` |

---

## 🚀 Running Locally

```bash
pip install -r requirements.txt
cp .env.example .env   # fill in GROQ_API_KEY, PLATFORM_API_KEY

# Chat UI
chainlit run app.py -w

# REST API + dashboard (separate terminal)
uvicorn api:app --reload --port 8001
```

- Chat UI: http://localhost:8000
- API docs: http://localhost:8001/docs
- Agent/workflow dashboard: http://localhost:8001/api/v1/dashboard

## ☁️ Deployment

A `Dockerfile` and `docker-compose.yml` are included for deploying
both services (Chainlit UI + REST API) to any container host
(Azure Container Apps, AWS ECS/Fargate, GCP Cloud Run, etc.):

```bash
cp .env.example .env   # fill in real values
docker compose up --build
```

This starts:
- `web` — the Chainlit UI on port 8000
- `api` — the FastAPI REST layer + dashboard on port 8001

Both share the `data/` and `history/` directories as volumes so
student profiles and workflow history persist across restarts;
mount those to persistent cloud storage (e.g. an EFS/Azure
Files/Filestore volume) in a real cloud deployment.

### One-click deploy to Render (student-project friendly)

For a free, publicly-reachable link without managing your own
cloud account, a `render.yaml` blueprint is included:

1. Push this repo to GitHub (keep `.env` out of it — it's already
   in `.gitignore`).
2. Go to [dashboard.render.com](https://dashboard.render.com) →
   **New → Blueprint** → select the repo.
3. Render reads `render.yaml` and provisions two free web services:
   - `placement-portal-ui` — the Chainlit chat UI
   - `placement-portal-api` — the FastAPI layer + dashboard
4. Fill in the requested secrets (`GOOGLE_API_KEY`, `GROQ_API_KEY`,
   `PLATFORM_API_KEY`, `CHAINLIT_AUTH_SECRET`) in Render's own
   secret store — never commit these.
5. Click **Apply**. You'll get two public URLs, e.g.
   `https://placement-portal-ui.onrender.com` and
   `https://placement-portal-api.onrender.com/docs`.

Note: Render's free tier sleeps after ~15 minutes of inactivity
and takes 30–60s to wake on the next request — fine for a demo or
viva, not for 24/7 uptime. Upgrade the plan later for always-on.