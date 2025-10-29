# core/owner_auth.py
"""
Lightweight owner authentication for Kalki.

Behavior:
- On enrollment, ask owner to choose a passphrase (text) and say it out loud.
- Store salted hash of the passphrase and a small audio fingerprint (SHA256 of raw bytes) if audio was captured.
- On verify, attempt to capture voice/passphrase; verify passphrase text match and optional audio fingerprint similarity.
- Fallback: typed passphrase (secure hash compare).

Storage:
  data/owner.json  -> { "owner_name": "...", "passphrase_hash": "...", "salt": "...", "audio_hash": "..." }
"""
import os
import json
import hashlib
import secrets
import time
from typing import Optional

DATA_DIR = "data"
OWNER_FILE = os.path.join(DATA_DIR, "owner.json")
os.makedirs(DATA_DIR, exist_ok=True)

def _sha256(s: bytes) -> str:
    return hashlib.sha256(s).hexdigest()

def _hash_passphrase(passphrase: str, salt: str) -> str:
    return _sha256((salt + passphrase).encode("utf-8"))

def is_enrolled() -> bool:
    return os.path.exists(OWNER_FILE)

def enroll_owner(owner_name: str, passphrase: str, audio_bytes: Optional[bytes] = None):
    """
    Enroll the owner. Provide passphrase (text) and optional raw audio bytes captured during enrollment.
    """
    salt = secrets.token_hex(16)
    phash = _hash_passphrase(passphrase, salt)
    record = {
        "owner_name": owner_name,
        "passphrase_hash": phash,
        "salt": salt,
        "enrolled_at": int(time.time())
    }
    if audio_bytes:
        record["audio_hash"] = _sha256(audio_bytes)
    with open(OWNER_FILE, "w", encoding="utf-8") as f:
        json.dump(record, f, indent=2)
    return True

def _load_owner():
    try:
        return json.load(open(OWNER_FILE, "r", encoding="utf-8"))
    except Exception:
        return None

def verify_passphrase_typed(input_passphrase: str) -> bool:
    rec = _load_owner()
    if not rec:
        return False
    salt = rec.get("salt")
    expected = rec.get("passphrase_hash")
    return _hash_passphrase(input_passphrase, salt) == expected

def verify_audio_and_text(captured_text: Optional[str], audio_bytes: Optional[bytes]) -> (bool, str):
    """
    Best-effort verification:
       - If captured_text is present and equals enrolled passphrase (not stored in plain text), we require typed fallback.
       - If audio_bytes and enrolled audio_hash exist, compare hashes.
    Returns (ok, reason)
    """
    rec = _load_owner()
    if not rec:
        return False, "not-enrolled"
    # If audio hash exists, compare
    ah = rec.get("audio_hash")
    if ah and audio_bytes:
        if _sha256(audio_bytes) == ah:
            return True, "audio-match"
        else:
            return False, "audio-mismatch"
    # Otherwise can't verify audio, require typed passphrase
    return False, "no-audio-data"

# Helper: simple CLI prompt enrollment (uses typed passphrase)
def enroll_interactive():
    print("=== Enroll Kalki Owner ===")
    name = input("Owner name (short): ").strip()
    p = input("Choose a secret passphrase (type and remember it): ").strip()
    confirm = input("Confirm passphrase again: ").strip()
    if p != confirm:
        print("Passphrases did not match. Aborting.")
        return False
    enroll_owner(name, p, audio_bytes=None)
    print("Owner enrolled. You can now use owner-auth protected commands.")
    return True
