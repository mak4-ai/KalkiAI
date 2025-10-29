import speech_recognition as sr
from langdetect import detect
from core.text_to_speech import speak

recognizer = sr.Recognizer()

# ===========================================================
# 🎧 LISTEN FOR WAKEWORD
# ===========================================================
def listen_for_wakeword(wakeword="kalki"):
    """Continuously listen for the wakeword to activate Kalki."""
    with sr.Microphone() as source:
        recognizer.adjust_for_ambient_noise(source, duration=0.5)
        print("[Listening] Say 'Kalki' to wake me up...")
        try:
            audio = recognizer.listen(source, timeout=3, phrase_time_limit=3)
            command = recognizer.recognize_google(audio).lower()
            if wakeword.lower() in command:
                print("[Wakeword Detected] Kalki activated!")
                return True
        except sr.WaitTimeoutError:
            return False
        except sr.UnknownValueError:
            return False
        except Exception as e:
            print(f"[Wake Error] {e}")
            return False
    return False


# ===========================================================
# 🎙️ MAIN VOICE COMMAND LISTENER
# ===========================================================
def listen_command():
    """Listen for user voice command after wakeword."""
    with sr.Microphone() as source:
        print("[Kalki] I’m listening...")
        recognizer.adjust_for_ambient_noise(source, duration=0.5)
        try:
            audio = recognizer.listen(source, timeout=8, phrase_time_limit=10)
            text = recognizer.recognize_google(audio)
            print(f"[You said] {text}")
            return text
        except sr.WaitTimeoutError:
            speak("I didn’t hear anything, boss.")
        except sr.UnknownValueError:
            speak("Sorry boss, I couldn’t understand you.")
        except Exception as e:
            speak("Something went wrong while listening.")
            print(f"[Listen Error] {e}")
        return None


# ===========================================================
# 🌐 LANGUAGE DETECTION
# ===========================================================
def detect_language(text):
    """Detect the spoken language automatically."""
    try:
        lang = detect(text)
        if lang in ["en", "hi", "mr"]:
            return lang
        return "en"
    except Exception:
        return "en"


# ===========================================================
# 🧠 ADVANCED INTERACTIVE LISTEN
# ===========================================================
def listen_interactive(prompt=""):
    """Ask user something and wait for reply via mic."""
    if prompt:
        speak(prompt)
    response = listen_command()
    return response
