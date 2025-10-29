import os
import json
import requests
import importlib
import traceback
from datetime import datetime
from core.text_to_speech import speak
from core.auto_rollback import create_backup, rollback_system

# =====================================================
# ⚙️ CONFIGURATION
# =====================================================
LOCAL_MANIFEST = "data/manifest.json"
REMOTE_MANIFEST_URL = "https://raw.githubusercontent.com/<your-username>/<your-repo>/main/manifest.json"
BACKUP_DIR = "data/backups"


# =====================================================
# 🧠 INITIALIZATION
# =====================================================
def ensure_manifest_exists():
    """Ensure local manifest and backup folders exist."""
    os.makedirs("data", exist_ok=True)
    os.makedirs(BACKUP_DIR, exist_ok=True)

    if not os.path.exists(LOCAL_MANIFEST):
        with open(LOCAL_MANIFEST, "w") as f:
            json.dump({"core": {}, "modules": {}}, f, indent=2)


# =====================================================
# 🌐 FETCH REMOTE MANIFEST (Online)
# =====================================================
def fetch_remote_manifest():
    """Try to fetch manifest from GitHub."""
    try:
        response = requests.get(REMOTE_MANIFEST_URL, timeout=10)
        if response.status_code == 200:
            print("[Updater] Remote manifest fetched successfully.")
            return response.json()
        else:
            print(f"[Updater] Failed to fetch manifest ({response.status_code})")
            return None
    except Exception as e:
        print(f"[Updater] Network error: {e}")
        return None


# =====================================================
# 🔍 CHECK LOCAL VS REMOTE (Online/Offline Hybrid)
# =====================================================
def check_for_updates():
    """Compare versions between local and remote manifests."""
    ensure_manifest_exists()

    local = json.load(open(LOCAL_MANIFEST))
    remote = fetch_remote_manifest()

    if not remote:
        speak("No internet, switching to offline mode for update check.")
        print("[Updater] Offline mode: no remote manifest found.")
        return []

    updates = []
    for section in ["core", "modules"]:
        for name, remote_info in remote.get(section, {}).items():
            local_ver = local.get(section, {}).get(name, {}).get("version", "0")
            if remote_info["version"] > local_ver:
                updates.append({
                    "section": section,
                    "name": name,
                    "url": remote_info["url"],
                    "version": remote_info["version"]
                })

    return updates


# =====================================================
# 🧾 UPDATE LOCAL MANIFEST
# =====================================================
def update_local_manifest(updates):
    """Write updated versions to local manifest."""
    local = json.load(open(LOCAL_MANIFEST))
    for item in updates:
        section = item["section"]
        name = item["name"]
        if section not in local:
            local[section] = {}
        local[section][name] = {"version": item["version"], "url": item["url"]}
    json.dump(local, open(LOCAL_MANIFEST, "w"), indent=2)


# =====================================================
# ⬇️ APPLY UPDATES
# =====================================================
def apply_updates(updates):
    """Download and apply updates safely with rollback protection."""
    if not updates:
        speak("No updates to apply, boss.")
        return

    # 🔒 Full system backup before update
    speak("Creating full system backup before update.")
    create_backup()

    try:
        for item in updates:
            section = item["section"]
            name = item["name"]
            url = item["url"]
            version = item["version"]

            file_path = os.path.join(section, f"{name}.py")
            speak(f"Updating {name} to version {version}, boss.")
            print(f"[Updater] Downloading {name}...")

            content = requests.get(url, timeout=10).text
            os.makedirs(section, exist_ok=True)

            with open(file_path, "w", encoding="utf-8") as f:
                f.write(content)

            importlib.reload(__import__(f"{section}.{name}", fromlist=["*"]))
            print(f"[Updater] Updated {name} → v{version}")

        # 🧾 Save new manifest versions
        update_local_manifest(updates)
        speak("All updates installed successfully, boss.")
        print("[Updater] Update completed successfully.")

    except Exception as e:
        print(f"[Updater Error] {e}")
        traceback.print_exc()
        speak("Update failed, boss. Rolling back to previous stable version.")
        rollback_system()
        speak("Rollback complete. System restored successfully.")


# =====================================================
# 🚀 MAIN SELF-UPDATE FUNCTION
# =====================================================
def self_update():
    """Main entry point — handles both online and offline modes."""
    speak("Checking for updates, boss...")
    updates = check_for_updates()

    if not updates:
        speak("Everything is already up to date, boss.")
        print("[Updater] No updates found.")
        return

    speak(f"I found {len(updates)} updates. Shall I install them?")
    from core.speech_recognition import listen_command
    response = listen_command().lower()

    if "yes" in response or "go" in response:
        apply_updates(updates)
    else:
        speak("Okay boss, I will skip updates for now.")
