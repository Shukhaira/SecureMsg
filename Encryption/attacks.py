"""
attacks.py — Attack Simulation Module
Secure Messaging System | Software Security HW

Simulates:
1. Man-in-the-Middle (MitM) — intercept & tamper with ciphertext
2. Replay Attack      — re-send an old message with its original ID
3. Brute Force        — try a list of common passwords against a user hash
"""

import copy
import time
import hashlib
from encryption import decrypt_message, hash_message
from logger import log_event
from messages import message_exists


# ── 1. Man-in-the-Middle Simulation ──────────────────────────────────────────

def simulate_mitm(original_payload: dict, key: bytes) -> dict:
    """
    Simulate a MitM attacker who intercepts and modifies the ciphertext.
    The HMAC check in decrypt_message will catch this.
    Returns the tampered payload (for demonstration).
    """
    log_event("ATTACK", "MitM simulation: attacker intercepted and modified ciphertext.")
    tampered = copy.deepcopy(original_payload)

    # Flip the first byte of ciphertext (base64-decode, modify, re-encode)
    import base64
    ct_bytes = bytearray(base64.b64decode(tampered["ciphertext"]))
    ct_bytes[0] ^= 0xFF  # flip all bits of first byte
    tampered["ciphertext"] = base64.b64encode(bytes(ct_bytes)).decode()

    log_event("ATTACK", "MitM: ciphertext tampered. HMAC should now fail on decrypt.")
    return tampered


def run_mitm_demo(payload: dict, key: bytes) -> dict:
    """Full MitM demo: tamper then try to decrypt. Returns result dict."""
    tampered = simulate_mitm(payload, key)
    success, result = decrypt_message(tampered, key)
    return {
        "attack": "Man-in-the-Middle",
        "tampered": True,
        "decrypt_success": success,
        "result": result,
        "conclusion": (
            "✅ Attack DETECTED — HMAC mismatch caught the tampering."
            if not success else
            "❌ Attack UNDETECTED (unexpected)."
        ),
    }   


# ── 2. Replay Attack Simulation ───────────────────────────────────────────────

def run_replay_demo(msg_id: int) -> dict:
    """
    Simulate an attacker replaying message with msg_id.
    Detection: check if the ID already exists in the store.
    """
    log_event("ATTACK", f"Replay attack simulation: re-sending message ID={msg_id}")
    already_seen = message_exists(msg_id)
    conclusion = (
        "✅ Attack DETECTED — duplicate message ID rejected."
        if already_seen else
        "⚠️  Message ID not found in store (nothing to replay)."
    )
    log_event("ATTACK", f"Replay result: {conclusion}")
    return {
        "attack": "Replay Attack",
        "replayed_id": msg_id,
        "detected": already_seen,
        "conclusion": conclusion,
    }


# ── 3. Brute Force Simulation ─────────────────────────────────────────────────

COMMON_PASSWORDS = [
    "123456", "password", "123456789", "12345678", "12345",
    "111111", "1234567", "sunshine", "qwerty", "iloveyou",
    "princess", "admin", "welcome", "666666", "abc123",
    "football", "monkey", "letmein", "shadow", "master",
]


def run_brute_force_demo(username: str, real_password: str | None = None) -> dict:
    """
    Simulate a brute-force attempt against a known username.
    Loads their stored salt+hash and tries COMMON_PASSWORDS.
    Optionally inserts real_password into the list to demo detection.
    """
    import json, os
    USERS_FILE = "users.json"
    if not os.path.exists(USERS_FILE):
        return {"attack": "Brute Force", "error": "No users registered yet."}

    with open(USERS_FILE) as f:
        users = json.load(f)

    if username not in users:
        return {"attack": "Brute Force", "error": f"User '{username}' not found."}

    record = users[username]
    salt = record["salt"]
    stored_hash = record["password_hash"]

    attempts = list(COMMON_PASSWORDS)
    if real_password:
        attempts.insert(5, real_password)  # plant the real password mid-list

    log_event("ATTACK", f"Brute-force simulation started against user: {username}")
    cracked = None
    for i, pwd in enumerate(attempts):
        trial_hash = hashlib.sha256((salt + pwd).encode()).hexdigest()
        time.sleep(0.01)  # simulate cost
        if trial_hash == stored_hash:
            cracked = pwd
            log_event("ATTACK", f"Brute-force: password cracked after {i+1} attempts: {pwd}")
            break

    if cracked:
        conclusion = f"⚠️  Password '{cracked}' found after {attempts.index(cracked)+1} attempt(s). Use a stronger password!"
    else:
        conclusion = f"✅ Password not in common list ({len(attempts)} attempts). Brute-force failed."

    log_event("ATTACK", f"Brute-force result for {username}: {conclusion}")
    return {
        "attack": "Brute Force",
        "username": username,
        "attempts": len(attempts),
        "cracked": cracked is not None,
        "cracked_password": cracked,
        "conclusion": conclusion,
    }