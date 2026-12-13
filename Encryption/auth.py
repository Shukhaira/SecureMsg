"""
auth.py — User Authentication Module
Secure Messaging System | Software Security HW
Handles registration, login, password hashing (SHA-256 + salt), and sessions.
"""

import hashlib
import os
import json
import time
from logger import log_event

USERS_FILE = "users.json"
SESSION_TIMEOUT = 1800  # 30 minutes

# In-memory session store: {username: {"token": ..., "expires": ...}}
_sessions: dict = {}


def _load_users() -> dict:
    if not os.path.exists(USERS_FILE):
        return {}
    with open(USERS_FILE, "r") as f:
        return json.load(f)


def _save_users(users: dict) -> None:
    with open(USERS_FILE, "w") as f:
        json.dump(users, f, indent=2)


def _hash_password(password: str, salt: str) -> str:
    """SHA-256 with a per-user salt."""
    return hashlib.sha256((salt + password).encode()).hexdigest()


def register_user(username: str, password: str) -> tuple[bool, str]:
    """Register a new user. Returns (success, message)."""
    users = _load_users()
    if username in users:
        return False, "Username already exists."
    if len(password) < 6:
        return False, "Password must be at least 6 characters."

    salt = os.urandom(16).hex()
    hashed = _hash_password(password, salt)
    users[username] = {"salt": salt, "password_hash": hashed}
    _save_users(users)
    log_event("AUTH", f"New user registered: {username}")
    return True, "Registration successful."


def login_user(username: str, password: str) -> tuple[bool, str]:
    """Authenticate user. Returns (success, session_token_or_message)."""
    users = _load_users()
    if username not in users:
        log_event("AUTH", f"Failed login — unknown user: {username}")
        return False, "Invalid username or password."

    record = users[username]
    hashed = _hash_password(password, record["salt"])
    if hashed != record["password_hash"]:
        log_event("AUTH", f"Failed login — wrong password for: {username}")
        return False, "Invalid username or password."

    # Create session token
    token = os.urandom(24).hex()
    _sessions[username] = {"token": token, "expires": time.time() + SESSION_TIMEOUT}
    log_event("AUTH", f"Successful login: {username}")
    return True, token


def logout_user(username: str) -> None:
    """Invalidate session."""
    if username in _sessions:
        del _sessions[username]
        log_event("AUTH", f"User logged out: {username}")


def is_session_valid(username: str, token: str) -> bool:
    """Check if a session token is still valid."""
    if username not in _sessions:
        return False
    session = _sessions[username]
    if session["token"] != token:
        return False
    if time.time() > session["expires"]:
        del _sessions[username]
        return False
    # Refresh expiry on activity
    _sessions[username]["expires"] = time.time() + SESSION_TIMEOUT
    return True


def get_all_users() -> list[str]:
    """Return list of all registered usernames."""
    return list(_load_users().keys())