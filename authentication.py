import json
import os
import hashlib


AUTH_FILE = os.path.join(
    os.path.dirname(__file__),
    "data",
    "users.json"
)


def _load_users():
    if not os.path.exists(AUTH_FILE):
        return {}

    try:
        with open(AUTH_FILE, "r", encoding="utf-8") as file:
            data = json.load(file)

        return data if isinstance(data, dict) else {}

    except (json.JSONDecodeError, OSError):
        return {}


def _save_users(users):
    os.makedirs(os.path.dirname(AUTH_FILE), exist_ok=True)

    with open(AUTH_FILE, "w", encoding="utf-8") as file:
        json.dump(users, file, indent=4)


def _hash_password(password):
    return hashlib.sha256(
        password.encode("utf-8")
    ).hexdigest()


def register_user(username, password):
    username = username.strip().lower()

    if not username or not password:
        return False, "Username and password are required."

    users = _load_users()

    if username in users:
        return False, "Username already exists."

    users[username] = {
        "password": _hash_password(password)
    }

    _save_users(users)

    return True, "Account created successfully."


def login_user(username, password):
    username = username.strip().lower()

    users = _load_users()

    if username not in users:
        return False

    return users[username]["password"] == _hash_password(password)


def user_exists(username):
    username = username.strip().lower()

    return username in _load_users()