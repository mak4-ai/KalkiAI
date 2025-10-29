import json
import time
import threading
from core.speech_recognition import listen_for_wakeword, listen_command, listen_interactive
from core.text_to_speech import speak
from core.command_processor import process_command
from core.memory_manager import initialize_memory
from core.personality_engine import get_response_tone
from core.smart_module_manager import add_module, remove_module, list_modules
from core.mode_controller import auto_switch, get_current_mode
from core.self_updater import self_update

# new imports (merged safely)
from core.voice_auth import prompt_and_verify_voice
from core.owner_auth import is_enrolled, enroll_interactive
from core.task_manager import TaskManager, background_task
from core.auto_manifest_sync import auto_manifest_sync
from core.task_dashboard import show_dashboard  # visual dashboard (voice-controlled)

# optional pentest wrapper (safe wrappers that check authorizations)
# ensure modules/pentest_tools.py exists or guard its usage
try:
    from modules.pentest_tools import nmap_scan  # example; only runs if authorized
except Exception:
    nmap_scan = None

# 🧩 Load settings
with open("config/settings.json", "r", encoding="utf-8") as f:
    settings = json.load(f)

USERNAME = settings.get("user_name", "Mak Ingale")

# Instantiate global Task Manager
TASK_MANAGER = TaskManager()

# ===========================================================
# 🧠 INITIALIZE SYSTEM
# ===========================================================
def initialize_kalki():
    """Boot up Kalki’s memory, ensure owner enrollment, and start update check."""
    initialize_memory()
    speak(f"Hello {USERNAME}! Kalki is online and ready to assist you.")
    print(f"[Kalki] Hello {USERNAME}! I’m online and ready.")

    # Ensure owner enrolled (typed enrollment fallback)
    if not is_enrolled():
        speak("Boss, I do not see an owner enrolled yet. Would you like to enroll now by speaking or typing a passphrase?")
        # attempt voice interactive enrollment prompt
        try:
            answer = listen_interactive("Would you like to enroll now? Say yes to proceed or no to skip.")
        except Exception:
            answer = None
        if answer and "yes" in answer.lower():
            # run interactive enrollment (typed fallback inside)
            enroll_interactive()
            speak("Enrollment complete. You are now the owner.")
        else:
            speak("Enrollment skipped. Owner-only commands will require typed passphrase until enroll.")

    # --- Start auto manifest sync in background (non-blocking) ---
    try:
        threading.Thread(target=auto_manifest_sync, daemon=True).start()
    except Exception as e:
        print(f"[Init] auto_manifest_sync error: {e}")

    # Auto-check updates in background thread (non-blocking)
    threading.Thread(target=auto_update_check, daemon=True).start()

    # Start background monitor to announce finished tasks
    threading.Thread(target=task_watcher_loop, daemon=True).start()


# ===========================================================
# 🔁 AUTO UPDATE CHECK
# ===========================================================
def auto_update_check():
    """Background update check on startup."""
    try:
        time.sleep(3)  # Let system boot fully first
        speak("Boss, I’m checking for updates in the background.")
        self_update()
    except Exception as e:
        print(f"[Auto Update Error] {e}")


# ===========================================================
# 🕵️ TASK WATCHER — announce finished tasks
# ===========================================================
def task_watcher_loop(poll_interval=2):
    """Watch tasks and announce when new tasks finish."""
    seen_done = set()
    while True:
        try:
            tasks = TASK_MANAGER.list_tasks()
            for tid, info in tasks.items():
                status = info.get("status")
                if status in ("done", "error", "cancelled") and tid not in seen_done:
                    seen_done.add(tid)
                    desc = info.get("desc") or "background job"
                    if status == "done":
                        speak(f"Task {desc} completed, boss.")
                    elif status == "cancelled":
                        speak(f"Task {desc} was cancelled, boss.")
                    else:
                        speak(f"Task {desc} finished with an error. Check console, boss.")
        except Exception as e:
            print(f"[TaskWatcher Error] {e}")
        time.sleep(poll_interval)


# ===========================================================
# 🧩 COMMAND HANDLER
# ===========================================================
def handle_command(command):
    """Handle the user's voice command safely and smartly."""
    try:
        # Store command in memory
        from core.memory_manager import remember_command
        remember_command(command)

        # Detect emotional tone
        tone = get_response_tone(command)

        # Auto-switch between SAFE or FULL mode
        mode = auto_switch(command)
        print(f"[Kalki] Current Mode → {mode.upper()}")

        cmd = command.lower().strip()

        # ------------------ Owner-protected: self-update ------------------
        if "update" in cmd and ("yourself" in cmd or "modules" in cmd or "all modules" in cmd):
            # Require owner authentication before performing updates
            ok, method, reason = prompt_and_verify_voice()
            if not ok:
                speak("I cannot proceed without owner authorization.")
                return
            speak("Starting self-update now, boss.")
            # schedule update as background job so updates don't block listening
            tid = TASK_MANAGER.schedule(background_task(self_update), desc="self-update")
            speak(f"Update scheduled as task {tid}. I will notify you when it finishes.")
            return

        # ------------------ Example: schedule a safe nmap scan ------------------
        # Voice command forms: "run nmap on 10.10.10.5" or "scan 10.10.10.5"
        if (cmd.startswith("run nmap") or cmd.startswith("scan ")) and nmap_scan:
            # require owner auth for network tests
            ok, method, reason = prompt_and_verify_voice()
            if not ok:
                speak("I cannot run network scans without owner authorization.")
                return

            # parse target from phrase
            # naive parsing: take last token as target
            parts = cmd.split()
            target = parts[-1]
            speak(f"Scheduling nmap scan for {target}.")
            # schedule wrapper that calls the pentest_tools.nmap_scan (which itself checks authorizations)
            async_task = background_task(nmap_scan, target_id=target, target_ip=target, image="kalki/sandbox:latest", nmap_args="-sC -sV -oX -", timeout=180)
            tid = TASK_MANAGER.schedule(async_task, desc=f"nmap {target}")
            speak(f"Scan scheduled as task {tid}. I will inform you when it completes.")
            return
        elif (cmd.startswith("run nmap") or cmd.startswith("scan ")) and not nmap_scan:
            speak("Nmap module is not available. Please install modules/pentest_tools.py.")

        # ------------------ Task management voice commands ------------------
        if cmd.startswith("what are you working on") or "what are you working on" in cmd:
            tasks = TASK_MANAGER.list_tasks()
            if not tasks:
                speak("I have no background tasks right now, boss.")
            else:
                summaries = []
                for tid, info in tasks.items():
                    summaries.append(f"{info.get('desc')} — {info.get('status')}")
                speak("I am currently working on: " + "; ".join(summaries))
            return

        if cmd.startswith("status of task") or cmd.startswith("status task"):
            # e.g., "status of task ab12cd34"
            tokens = cmd.split()
            if len(tokens) >= 4:
                tid = tokens[-1]
                info = TASK_MANAGER.get_task_info(tid)
                if info:
                    speak(f"Task {tid} status is {info.get('status')}")
                else:
                    speak("I could not find that task id.")
            else:
                speak("Please tell me the task id to check status.")
            return

        if cmd.startswith("cancel task"):
            tokens = cmd.split()
            if len(tokens) >= 3:
                tid = tokens[-1]
                ok, msg = TASK_MANAGER.cancel_task(tid)
                if ok:
                    speak(f"Task {tid} cancelled, boss.")
                else:
                    speak(f"Unable to cancel task {tid}: {msg}")
            else:
                speak("Please tell me the task id to cancel.")
            return

        # ------------------ Module management ------------------
        if cmd.startswith("add module"):
            module_name = cmd.split("add module")[-1].strip()
            response = add_module(module_name)
            speak(response)
            return

        if cmd.startswith("remove module"):
            module_name = cmd.split("remove module")[-1].strip()
            response = remove_module(module_name)
            speak(response)
            return

        if cmd in ["list modules", "show modules"]:
            modules = list_modules()
            active = ", ".join(modules.get("active", []))
            removed = ", ".join(modules.get("removed", []))
            msg = f"Active modules: {active or 'none'}. Removed modules: {removed or 'none'}."
            speak(msg)
            return

        # ------------------ Dashboard control ------------------
        if "show dashboard" in cmd or "show live" in cmd or "show tasks" in cmd:
            speak("Okay boss, opening the live dashboard. Say 'close dashboard' to stop it.")
            try:
                # show_dashboard will listen for "close" voice internally
                show_dashboard(TASK_MANAGER)
            except Exception as e:
                print(f"[Dashboard Error] {e}")
                speak("I could not open the dashboard right now.")
            return

        if "close dashboard" in cmd or "hide dashboard" in cmd:
            # dashboard closes itself when you say "close dashboard" inside it;
            # this branch exists so users can use it outside too
            speak("If the dashboard is open, say 'close dashboard' inside it to close.")
            return

        # ------------------ Default command processing ------------------
        # pass to existing command processor for everything else
        response = process_command(command, settings)
        print(f"Kalki ({tone}, {mode} mode): {response}")
        speak(response)

    except Exception as e:
        print(f"[ERROR] {e}")
        speak("Something went wrong, boss.")


# ===========================================================
# 🚀 MAIN LOOP
# ===========================================================
def main():
    initialize_kalki()
    while True:
        wake = listen_for_wakeword("kalki")  # Activate on “kalki”
        if wake:
            speak(f"Yes {USERNAME}, I’m listening.")
            print(f"[Kalki] Listening...")
            command = listen_command()

            if command:
                handle_command(command)
            else:
                speak("Sorry, I didn’t catch that.")
        time.sleep(0.5)


# ===========================================================
# 🧠 RUN SYSTEM
# ===========================================================
if __name__ == "__main__":
    main()
