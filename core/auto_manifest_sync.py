import os
import json
import hashlib
from datetime import datetime
from core.text_to_speech import speak

LOCAL_MANIFEST = "data/manifest.json"
HASH_RECORD = "data/file_hashes.json"

def calculate_hash(file_path):
    """Generate SHA256 hash for file comparison."""
    with open(file_path, "rb") as f:
        return hashlib.sha256(f.read()).hexdigest()

def ensure_files_exist():
    os.makedirs("data", exist_ok=True)
    if not os.path.exists(LOCAL_MANIFEST):
        with open(LOCAL_MANIFEST, "w") as f:
            json.dump({"core": {}, "modules": {}}, f, indent=2)
    if not os.path.exists(HASH_RECORD):
        with open(HASH_RECORD, "w") as f:
            json.dump({}, f)

def load_json(file_path):
    with open(file_path, "r", encoding="utf-8") as f:
        return json.load(f)

def save_json(file_path, data):
    with open(file_path, "w", encoding="utf-8") as f:
        json.dump(data, f, indent=2)

def increment_version(version):
    try:
        major, minor = map(int, version.split("."))
        return f"{major}.{minor + 1}"
    except:
        return "1.0"

def auto_manifest_sync():
    """Auto-update local manifest when files are changed."""
    ensure_files_exist()
    manifest = load_json(LOCAL_MANIFEST)
    hashes = load_json(HASH_RECORD)

    changed_files = []
    for section in ["core", "modules"]:
        if not os.path.exists(section):
            continue
        for file in os.listdir(section):
            if file.endswith(".py"):
                path = os.path.join(section, file)
                name = file.replace(".py", "")
                current_hash = calculate_hash(path)
                old_hash = hashes.get(path)

                # Detect change
                if old_hash != current_hash:
                    print(f"[Sync] Detected change in {path}")
                    hashes[path] = current_hash
                    if section not in manifest:
                        manifest[section] = {}
                    version = manifest[section].get(name, {}).get("version", "1.0")
                    new_version = increment_version(version)
                    manifest[section][name] = {
                        "version": new_version,
                        "url": f"https://raw.githubusercontent.com/<your-username>/<your-repo>/main/{section}/{file}"
                    }
                    changed_files.append((name, new_version))

    # Save updates
    save_json(LOCAL_MANIFEST, manifest)
    save_json(HASH_RECORD, hashes)

    if changed_files:
        speak("Boss, I detected local file updates and synced manifest automatically.")
        for name, ver in changed_files:
            print(f"[Updated] {name} → version {ver}")
    else:
        print("[Sync] No changes detected.")

