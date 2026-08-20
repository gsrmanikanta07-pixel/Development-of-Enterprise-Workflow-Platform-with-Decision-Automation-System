# ============================================================
# STUDENT PROFILE, CREDENTIALS & HISTORY STORE (long-term memory)
#
# Persists student profiles, user credentials, and chat histories
# to JSON files on disk so the portal remembers returning users.
# ============================================================

import hashlib
import json
import os
from datetime import datetime
from langchain_core.messages import HumanMessage, AIMessage

STORE_FILE = os.path.abspath(
    os.path.join(os.path.dirname(__file__), "..", "data", "student_profiles.json")
)

CREDS_FILE = os.path.abspath(
    os.path.join(os.path.dirname(__file__), "..", "data", "user_credentials.json")
)

HISTORY_FILE = os.path.abspath(
    os.path.join(os.path.dirname(__file__), "..", "data", "chat_history.json")
)


# ============================================================
# CREDENTIALS & USER REGISTRATION LOGIC
# ============================================================

def hash_password(password: str) -> str:
    """Generates a secure SHA-256 hash for passwords."""
    return hashlib.sha256(password.encode('utf-8')).hexdigest()


def load_credentials() -> dict:
    """Load username-password mapping from JSON storage."""
    if not os.path.exists(CREDS_FILE):
        return {}
    try:
        with open(CREDS_FILE, "r", encoding="utf-8") as file:
            data = json.load(file)
            return data if isinstance(data, dict) else {}
    except (json.JSONDecodeError, OSError):
        return {}


def register_new_user(username: str, password: str, name: str = "") -> bool:
    """
    Registers new user credentials with hashed passwords and initializes a clean profile.
    """
    user_key = _normalize_id(username)
    creds = load_credentials()

    # Save SHA-256 hashed password
    creds[user_key] = hash_password(password)
    try:
        os.makedirs(os.path.dirname(CREDS_FILE), exist_ok=True)
        with open(CREDS_FILE, "w", encoding="utf-8") as file:
            json.dump(creds, file, indent=4, ensure_ascii=False)
    except OSError as error:
        print("Credentials store error:", error)
        return False

    # Initialize a default profile if one does not exist yet
    existing_profile = load_student_profile(user_key)
    if not existing_profile:
        default_profile = {
            "name": name or username.capitalize(),
            "branch": "CSE",
            "year": "3rd Year",
            "cgpa": 8.0,
            "skills": ["Python", "Java", "SQL"],
            "target_role": "Software Engineer",
            "job_role": "Software Engineer",
            "projects": "Not provided",
            "experience": "Not provided",
            "certifications": "Not provided"
        }
        save_student_profile(user_key, default_profile)

    return True


# ============================================================
# STUDENT PROFILE PERSISTENCE LOGIC
# ============================================================

def _load_all():
    if not os.path.exists(STORE_FILE):
        return {}

    try:
        with open(STORE_FILE, "r", encoding="utf-8") as file:
            data = json.load(file)

        if isinstance(data, dict):
            return data

        return {}

    except (json.JSONDecodeError, OSError):
        return {}


def _save_all(data):
    try:
        os.makedirs(os.path.dirname(STORE_FILE), exist_ok=True)

        with open(STORE_FILE, "w", encoding="utf-8") as file:
            json.dump(data, file, indent=4, ensure_ascii=False)

        return True

    except OSError as error:
        print("Student profile store error:", error)
        return False


def _normalize_id(student_id):
    return str(student_id or "default_user").strip().lower() or "default_user"


def save_student_profile(student_id, profile):
    """
    Save/overwrite the stored profile for `student_id`.
    `profile` should be a dict, e.g.
    {"name": ..., "branch": ..., "year": ..., "cgpa": ...,
     "skills": [...], "target_role": ...}
    """
    if not isinstance(profile, dict):
        print("Student profile store error: profile must be a dict")
        return False

    student_id = _normalize_id(student_id)

    data = _load_all()
    data[student_id] = profile

    return _save_all(data)


def load_student_profile(student_id):
    """
    Return the stored profile dict for `student_id`, or {} if
    none exists yet.
    """
    student_id = _normalize_id(student_id)
    data = _load_all()
    return data.get(student_id, {})


def get_student_profile(student_id="default_user"):
    """
    Alias for load_student_profile to satisfy imports in agent_tools.py
    """
    return load_student_profile(student_id)


def delete_student_profile(student_id):
    student_id = _normalize_id(student_id)
    data = _load_all()

    if student_id in data:
        del data[student_id]
        return _save_all(data)

    return True


def list_student_ids():
    return list(_load_all().keys())


# ============================================================
# MULTI-THREAD CHAT HISTORY PERSISTENCE LOGIC
# ============================================================

def _serialize_message(msg):
    """Converts LangChain message objects or dicts into JSON-serializable dictionaries."""
    if isinstance(msg, HumanMessage):
        return {"role": "user", "content": msg.content}
    elif isinstance(msg, AIMessage):
        return {"role": "assistant", "content": msg.content}
    elif isinstance(msg, dict):
        return {"role": msg.get("role", "user"), "content": msg.get("content", "")}
    return {"role": "user", "content": str(msg)}


def _deserialize_message(msg_dict):
    """Converts serialized dictionaries back to LangChain message objects."""
    if isinstance(msg_dict, dict):
        role = msg_dict.get("role")
        content = msg_dict.get("content", "")
        if role == "user":
            return HumanMessage(content=content)
        elif role == "assistant":
            return AIMessage(content=content)
    return HumanMessage(content=str(msg_dict))


def save_chat_history(username: str, messages: list, thread_id: str = None, title: str = None):
    """
    Saves or updates a specific chat thread for a user.
    If no thread_id is provided, defaults to the active thread or creates a new dated thread.
    """
    user_key = _normalize_id(username)

    data = {}
    if os.path.exists(HISTORY_FILE):
        try:
            with open(HISTORY_FILE, "r", encoding="utf-8") as f:
                data = json.load(f)
        except Exception:
            data = {}

    user_data = data.get(user_key, {})

    # Migrate legacy history structure (list) to dict format
    if isinstance(user_data, list):
        legacy_id = f"thread_{datetime.now().strftime('%Y%m%d_%H%M%S')}"
        user_data = {
            "active_thread_id": legacy_id,
            "threads": [
                {
                    "thread_id": legacy_id,
                    "title": "Placement Readiness Session",
                    "created_at": datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
                    "updated_at": datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
                    "messages": user_data
                }
            ]
        }

    threads = user_data.get("threads", [])
    target_thread_id = thread_id or user_data.get("active_thread_id") or f"thread_{datetime.now().strftime('%Y%m%d_%H%M%S')}"

    serialized_msgs = [_serialize_message(m) for m in messages]

    found = False
    for t in threads:
        if t.get("thread_id") == target_thread_id:
            t["messages"] = serialized_msgs
            t["updated_at"] = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
            if title:
                t["title"] = title
            found = True
            break

    if not found:
        threads.insert(0, {
            "thread_id": target_thread_id,
            "title": title or f"Session {datetime.now().strftime('%b %d, %H:%M')}",
            "created_at": datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
            "updated_at": datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
            "messages": serialized_msgs
        })

    data[user_key] = {
        "active_thread_id": target_thread_id,
        "threads": threads
    }

    try:
        os.makedirs(os.path.dirname(HISTORY_FILE), exist_ok=True)
        with open(HISTORY_FILE, "w", encoding="utf-8") as f:
            json.dump(data, f, indent=4, ensure_ascii=False)
    except OSError as e:
        print("Error saving chat history:", e)


def load_chat_history(username: str, thread_id: str = None) -> list:
    """
    Loads past messages for a specific thread (or active thread) and converts them to LangChain objects.
    """
    user_key = _normalize_id(username)
    if not os.path.exists(HISTORY_FILE):
        return []

    try:
        with open(HISTORY_FILE, "r", encoding="utf-8") as f:
            data = json.load(f)

        user_data = data.get(user_key, {})

        # Backward compatibility for flat list structure
        if isinstance(user_data, list):
            return [_deserialize_message(item) for item in user_data]

        threads = user_data.get("threads", [])
        target_id = thread_id or user_data.get("active_thread_id")

        if not target_id and threads:
            target_id = threads[0].get("thread_id")

        for t in threads:
            if t.get("thread_id") == target_id:
                return [_deserialize_message(item) for item in t.get("messages", [])]

        return []
    except Exception as e:
        print("Error loading chat history:", e)
        return []


def get_user_threads(username: str) -> list:
    """Returns metadata for all chat threads belonging to a user."""
    user_key = _normalize_id(username)
    if not os.path.exists(HISTORY_FILE):
        return []

    try:
        with open(HISTORY_FILE, "r", encoding="utf-8") as f:
            data = json.load(f)

        user_data = data.get(user_key, {})
        if isinstance(user_data, list):
            return [{"thread_id": "legacy", "title": "Placement Session", "messages_count": len(user_data)}]

        return user_data.get("threads", [])
    except Exception:
        return []