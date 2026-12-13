# SecureMsg — Encrypted Messaging System

A desktop demo application built for a Software Security course assignment. SecureMsg is a Tkinter GUI app that lets two registered users exchange AES-256 encrypted messages, and includes a built-in lab for simulating and detecting common attacks (man-in-the-middle, replay, brute force) against the system.

## Features

- **User accounts** — registration and login with SHA-256 + per-user salt password hashing and session tokens (`auth.py`).
- **Encrypted messaging** — AES-256-CBC encryption with random IVs and HMAC-SHA256 message integrity tags; per-conversation keys are generated with `os.urandom` and never hardcoded (`encryption.py`).
- **Message store** — only ciphertext, IV, and HMAC are persisted; plaintext is never written to disk (`messages.py`).
- **Attack simulation lab** — a dedicated UI page to run and observe:
  - *Man-in-the-Middle*: tampers with ciphertext in transit and shows the HMAC check catching it.
  - *Replay Attack*: re-sends a previously used message ID and shows duplicate-ID detection.
  - *Brute Force*: tries a list of common passwords against a chosen user's stored hash.
  (`attacks.py`)
- **Security logging** — timestamped, categorized log of auth events, encrypt/decrypt operations, failures, and attack simulations, viewable in-app (`logger.py`, `security.log`).

## Project Structure

```
Encryption/
├── main.py            # Tkinter GUI — app shell, navigation, and all pages
├── auth.py            # Registration, login, password hashing, sessions
├── encryption.py       # Key management, AES-256-CBC encrypt/decrypt, HMAC
├── messages.py         # Encrypted message storage and retrieval
├── attacks.py          # MitM, replay, and brute-force attack simulations
├── logger.py           # Event logging utilities
├── users.json           # Registered users (salt + password hash)
├── keys.json            # Per-conversation AES keys (base64-encoded)
├── messages.json        # Stored encrypted messages
├── security.log         # Generated security event log
├── requirements.txt      # Python dependencies
└── Report/
    └── Shukhaira_ThahaKunju_SoftwareSecurity_Report.pdf  # Write-up / report
```

## Requirements

- Python 3.10+ (uses modern type-hint syntax like `bytes | None`)
- Tkinter (included with most standard Python installs)
- [`cryptography`](https://pypi.org/project/cryptography/) >= 41.0.0

## Setup

```bash
cd Encryption
pip install -r requirements.txt
```

## Usage

```bash
python main.py
```

1. From the landing page, **create an account** or **sign in**.
2. Open **Chat**, pick a conversation partner, and send messages — they're encrypted with a per-pair AES key before storage and decrypted on display.
3. Open **Attacks** to run the MitM, replay, or brute-force demos against your own data and see whether the system detects each attack.
4. Open **Logs** to review the security event history, or clear it.

## Security Notes

- Keys are generated with `os.urandom(32)` (256-bit AES) and are unique per conversation pair; they are stored locally in `keys.json`, not hardcoded.
- Every encrypted message carries an HMAC-SHA256 tag computed over the IV and ciphertext, so any tampering is detected before decryption proceeds.
- Replay protection relies on checking whether a message ID has already been seen in the local store.
- Password storage uses SHA-256 with a unique random salt per user (not a slow KDF like bcrypt/Argon2/PBKDF2) — adequate for this educational demo, but a production system should use a dedicated password-hashing algorithm.
- The attack simulations in `attacks.py` only operate on this application's own local, locally-generated data (your own test users and messages). They are teaching tools meant to demonstrate why the integrity and replay protections matter, not tools for attacking other systems.
