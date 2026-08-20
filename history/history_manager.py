import json
import os
from datetime import datetime


HISTORY_FILE = os.path.join(
    os.path.dirname(__file__),
    "history.json"
)


def _load_history():
    if not os.path.exists(HISTORY_FILE):
        return []

    try:
        with open(
            HISTORY_FILE,
            "r",
            encoding="utf-8"
        ) as file:
            data = json.load(file)

        if isinstance(data, list):
            return data

        return []

    except (json.JSONDecodeError, OSError):
        return []


def _save_history(history):
    try:
        with open(
            HISTORY_FILE,
            "w",
            encoding="utf-8"
        ) as file:
            json.dump(
                history,
                file,
                indent=4,
                ensure_ascii=False
            )

        return True

    except OSError as error:
        print(
            "History file error:",
            error
        )

        return False


def add_history(
    action,
    username="anonymous",
    details=None
):
    history = _load_history()

    entry = {
        "timestamp": datetime.now().isoformat(
            timespec="seconds"
        ),
        "username": username or "anonymous",
        "action": action or "",
        "details": details or {}
    }

    history.append(entry)

    _save_history(history)

    return entry


def get_history(username=None):
    history = _load_history()

    if username:
        return [
            entry
            for entry in history
            if entry.get("username") == username
        ]

    return history


def clear_history(username=None):
    history = _load_history()

    if username:
        history = [
            entry
            for entry in history
            if entry.get("username") != username
        ]
    else:
        history = []

    return _save_history(history)


def get_history_count(username=None):
    return len(
        get_history(username)
    )
