# core/voice_auth.py
"""
Voice-friendly authentication flow.
Tries to capture spoken passphrase using your existing speech recognition function.
Adjust `listen_command()` import to match your code.
"""

import time
from core.text_to_speech import speak

# Attempt to import your speech function. If names differ, adjust accordingly.
try:
    # common names used earlier in project
    from core.speech_recognition import listen_command, listen_raw_audio
except Exception:
    listen_command = None
    listen_raw_audio = None

from core.owner_auth import verify_passphrase_typed, verify_audio_and_text

def prompt_and_verify_voice(timeout=10):
    """
    Try to capture spoken passphrase and raw audio if supported.
    Returns (ok:bool, method:str, reason:str)
    """
    speak("Please say your secret passphrase now.", language="en")
    # If raw audio capture function exists, try to use it
    audio_bytes = None
    captured_text = None
    if listen_raw_audio:
        # Listen_raw_audio is expected to return (text, raw_bytes) or just raw_bytes depending on your implementation.
        try:
            res = listen_raw_audio(timeout=timeout)
            # res can be tuple (text, raw) or raw bytes; handle both
            if isinstance(res, tuple) and len(res) == 2:
                captured_text, audio_bytes = res
            elif isinstance(res, bytes):
                audio_bytes = res
            elif isinstance(res, str):
                captured_text = res
        except Exception:
            pass

    # If we have a text-only listener, try that
    if not audio_bytes and listen_command:
        try:
            captured_text = listen_command()
        except Exception:
            captured_text = None

    # Try verifying audio fingerprint if available
    ok, reason = verify_audio_and_text(captured_text, audio_bytes)
    if ok:
        speak("Authentication successful.", language="en")
        return True, "audio", reason

    # Fall back to typed passphrase verification
    speak("Could not verify by voice. Please type your passphrase.", language="en")
    try:
        typed = input("Enter your passphrase: ").strip()
    except Exception:
        typed = None
    if typed and verify_passphrase_typed(typed):
        speak("Authentication successful.", language="en")
        return True, "typed", "typed-match"
    speak("Authentication failed.", language="en")
    return False, "failed", reason
