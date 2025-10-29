# core/personality_engine.py
import random

def get_response_tone(command: str) -> str:
    """Decide tone based on what user says."""
    cmd = command.lower()
    if any(word in cmd for word in ["thank", "great", "awesome", "love"]):
        return "happy"
    elif any(word in cmd for word in ["sad", "upset", "bad", "sorry"]):
        return "calm"
    elif any(word in cmd for word in ["angry", "error", "problem"]):
        return "serious"
    elif any(word in cmd for word in ["hello", "hi", "hey", "yo"]):
        return "excited"
    return random.choice(["neutral", "calm", "happy"])
