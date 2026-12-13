"""
messages.py — Message Storage
Secure Messaging System | Software Security HW
Stores encrypted messages (ciphertext only — never plaintext at rest).
"""

import json
import os
import time

MESSAGES_FILE = "messages.json"


def _load() -> list:
    if not os.path.exists(MESSAGES_FILE):
        return []
    with open(MESSAGES_FILE, "r") as f:
        return json.load(f)


def _save(data: list) -> None:
    with open(MESSAGES_FILE, "w") as f:
        json.dump(data, f, indent=2)


def store_message(sender: str, recipient: str, payload: dict) -> int:
    """
    Store an encrypted message payload.
    Returns the message ID (used for replay attack detection).
    """
    msgs = _load()
    msg_id = len(msgs) + 1
    entry = {
        "id": msg_id,
        "sender": sender,
        "recipient": recipient,
        "timestamp": time.time(),
        "payload": payload,          # {iv, ciphertext, hmac}
    }
    msgs.append(entry)
    _save(msgs)
    return msg_id


def get_conversation(user_a: str, user_b: str) -> list:
    """Return all messages between two users (encrypted), oldest first."""
    msgs = _load()
    return [
        m for m in msgs
        if (m["sender"] == user_a and m["recipient"] == user_b)
        or (m["sender"] == user_b and m["recipient"] == user_a)
    ]


def message_exists(msg_id: int) -> bool:
    """Check if a message ID already exists (for replay detection)."""
    msgs = _load()
    return any(m["id"] == msg_id for m in msgs)