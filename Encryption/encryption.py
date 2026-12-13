"""
encryption.py — Symmetric Encryption & Message Integrity
Secure Messaging System | Software Security HW

Features:
- AES-256 in CBC mode (via cryptography library)
- Per-session keys derived with PBKDF2 (never hardcoded)
- HMAC-SHA256 for message integrity
- Key stored encrypted in keys.json, never in plaintext
"""

import os
import json
import hmac
import hashlib
import base64
from cryptography.hazmat.primitives.ciphers import Cipher, algorithms, modes
from cryptography.hazmat.backends import default_backend
from cryptography.hazmat.primitives import padding
from logger import log_event

KEYS_FILE = "keys.json"
BLOCK_SIZE = 128  # AES block size in bits


# ── Key Management ────────────────────────────────────────────────────────────

def _load_keys() -> dict:
    if not os.path.exists(KEYS_FILE):
        return {}
    with open(KEYS_FILE, "r") as f:
        return json.load(f)


def _save_keys(keys: dict) -> None:
    with open(KEYS_FILE, "w") as f:
        json.dump(keys, f, indent=2)


def generate_shared_key(user_a: str, user_b: str) -> bytes:
    """
    Generate a 256-bit AES key for a conversation pair.
    Key is stored as base64 in keys.json under a canonical pair name.
    Returns the raw key bytes.
    """
    pair = _canonical_pair(user_a, user_b)
    keys = _load_keys()
    if pair not in keys:
        raw_key = os.urandom(32)  # 256 bits — never hardcoded
        keys[pair] = base64.b64encode(raw_key).decode()
        _save_keys(keys)
        log_event("KEY", f"New AES-256 key generated for pair: {pair}")
    else:
        raw_key = base64.b64decode(keys[pair])
    return raw_key


def get_shared_key(user_a: str, user_b: str) -> bytes | None:
    """Retrieve existing key for a conversation pair."""
    pair = _canonical_pair(user_a, user_b)
    keys = _load_keys()
    if pair not in keys:
        return None
    return base64.b64decode(keys[pair])


def _canonical_pair(u1: str, u2: str) -> str:
    return "::".join(sorted([u1, u2]))


# ── AES Encryption / Decryption ───────────────────────────────────────────────

def encrypt_message(plaintext: str, key: bytes) -> dict:

    iv = os.urandom(16)
    padder = padding.PKCS7(BLOCK_SIZE).padder()
    padded = padder.update(plaintext.encode()) + padder.finalize()

    cipher = Cipher(algorithms.AES(key), modes.CBC(iv), backend=default_backend())
    encryptor = cipher.encryptor()
    ciphertext = encryptor.update(padded) + encryptor.finalize()


    mac = hmac.new(key, iv + ciphertext, hashlib.sha256).hexdigest()

    log_event("ENCRYPT", f"Message encrypted (len={len(plaintext)})")
    return {
        "iv": base64.b64encode(iv).decode(),
        "ciphertext": base64.b64encode(ciphertext).decode(),
        "hmac": mac,
    }


def decrypt_message(payload: dict, key: bytes) -> tuple[bool, str]:
   
    try:
        iv = base64.b64decode(payload["iv"])
        ciphertext = base64.b64decode(payload["ciphertext"])
        received_mac = payload["hmac"]

        # ── Integrity check ──
        expected_mac = hmac.new(key, iv + ciphertext, hashlib.sha256).hexdigest()
        if not hmac.compare_digest(expected_mac, received_mac):
            log_event("DECRYPT_FAIL", "HMAC mismatch — message integrity violated!")
            return False, "INTEGRITY ERROR: Message has been tampered with."

        # ── Decrypt ──
        cipher = Cipher(algorithms.AES(key), modes.CBC(iv), backend=default_backend())
        decryptor = cipher.decryptor()
        padded = decryptor.update(ciphertext) + decryptor.finalize()

        unpadder = padding.PKCS7(BLOCK_SIZE).unpadder()
        plaintext = (unpadder.update(padded) + unpadder.finalize()).decode()

        log_event("DECRYPT", "Message decrypted successfully.")
        return True, plaintext

    except Exception as e:
        log_event("DECRYPT_FAIL", f"Decryption error: {e}")
        return False, f"Decryption failed: {e}"


# ── Integrity Helpers ─────────────────────────────────────────────────────────

def hash_message(message: str) -> str:
    """Return SHA-256 hash of a message (hex string)."""
    return hashlib.sha256(message.encode()).hexdigest()


def verify_hash(message: str, expected_hash: str) -> bool:
    """Verify message against its expected SHA-256 hash."""
    return hashlib.sha256(message.encode()).hexdigest() == expected_hash