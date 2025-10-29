# core/mode_controller.py
import psutil
from textblob import TextBlob
from core.text_to_speech import speak

# Global mode state
CURRENT_MODE = "SAFE"  # Default mode

def get_current_mode():
    return CURRENT_MODE

def analyze_command_context(command: str):
    """Analyze command and decide what kind of task it is."""
    risky_keywords = ["download", "install", "module", "execute", "run", "virus", "exploit"]
    emotional_keywords = ["love", "sad", "angry", "happy", "miss", "lonely"]
    work_keywords = ["open", "file", "search", "calculate", "code", "project"]

    if any(word in command.lower() for word in risky_keywords):
        return "risky"
    elif any(word in command.lower() for word in emotional_keywords):
        return "emotional"
    elif any(word in command.lower() for word in work_keywords):
        return "work"
    else:
        return "neutral"

def analyze_emotion(text: str):
    """Detect tone from user text."""
    analysis = TextBlob(text)
    polarity = analysis.sentiment.polarity
    if polarity > 0.4:
        return "positive"
    elif polarity < -0.3:
        return "negative"
    return "neutral"

def get_system_status():
    """Monitor CPU and RAM usage."""
    cpu = psutil.cpu_percent(interval=0.5)
    mem = psutil.virtual_memory().percent
    return {"cpu": cpu, "memory": mem}

def should_switch_to_safe(command_type, system_status):
    """Decide if system should shift to SAFE mode."""
    if command_type == "risky":
        return True
    if system_status["cpu"] > 85 or system_status["memory"] > 85:
        return True
    return False

def auto_decide_mode(command: str):
    """Kalki auto decides whether to stay SAFE or FULL."""
    global CURRENT_MODE

    command_type = analyze_command_context(command)
    emotion = analyze_emotion(command)
    system_status = get_system_status()

    # Decision rules
    if should_switch_to_safe(command_type, system_status):
        if CURRENT_MODE != "SAFE":
            CURRENT_MODE = "SAFE"
            speak("Switching to Safe Mode for protection, boss.")
        return CURRENT_MODE

    if command_type == "emotional" or emotion in ["positive", "negative"]:
        if CURRENT_MODE != "FULL":
            CURRENT_MODE = "FULL"
            speak("I’m switching to Full Mode, boss. Emotionally connected.")
        return CURRENT_MODE

    if command_type == "work":
        CURRENT_MODE = "FULL"
    else:
        CURRENT_MODE = "SAFE"

    return CURRENT_MODE
