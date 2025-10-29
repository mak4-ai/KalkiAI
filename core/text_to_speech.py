# core/text_to_speech.py
import pyttsx3
import random

engine = pyttsx3.init()
voices = engine.getProperty("voices")
engine.setProperty("voice", voices[1].id)  # female Indian voice
engine.setProperty("rate", 175)

def speak(text):
    """Convert text to speech with natural tone."""
    print(f"Kalki (speaking): {text}")
    engine.say(text)
    engine.runAndWait()

def speak_emotion(text, emotion="neutral"):
    """Change voice tone slightly by emotion."""
    rate = engine.getProperty("rate")
    if emotion == "happy":
        engine.setProperty("rate", rate + 20)
    elif emotion == "calm":
        engine.setProperty("rate", rate - 10)
    elif emotion == "serious":
        engine.setProperty("rate", rate - 25)
    elif emotion == "excited":
        engine.setProperty("rate", rate + 35)
    else:
        engine.setProperty("rate", 175)
    speak(text)
