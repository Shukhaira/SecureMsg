"""
logger.py — Logging System
Secure Messaging System | Software Security HW
Logs: login attempts, encryption events, failed decryptions, attack simulations.
"""

import os
import time
from datetime import datetime

LOG_FILE = "security.log"


def log_event(category: str, message: str) -> None:
    """Append a timestamped log entry."""
    timestamp = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
    entry = f"[{timestamp}] [{category}] {message}\n"
    with open(LOG_FILE, "a", encoding="utf-8") as f:
        f.write(entry)


def read_logs(limit: int = 100) -> list[str]:
    """Return the last `limit` log lines."""
    if not os.path.exists(LOG_FILE):
        return []
    with open(LOG_FILE, "r", encoding="utf-8") as f:
        lines = f.readlines()
    return [l.rstrip() for l in lines[-limit:]]