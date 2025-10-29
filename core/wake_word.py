# core/wake_word.py
import speech_recognition as sr

def listen_for_wake_word(wake_word="kalki"):
    recognizer = sr.Recognizer()
    with sr.Microphone() as source:
        print(f"🎧 Listening for wake word '{wake_word}'...")
        recognizer.pause_threshold = 1
        audio = recognizer.listen(source)

    try:
        command = recognizer.recognize_google(audio, language='en-IN')
        command = command.lower()
        if wake_word in command:
            print(f"✅ Wake word detected: {command}")
            return True
        return False
    except sr.UnknownValueError:
        return False
    except sr.RequestError:
        print("⚠️ Speech service error.")
        return False
