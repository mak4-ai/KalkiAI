# core/module_manager_safe.py
import os
import json
import importlib
import hashlib
import time
import shutil
import subprocess
from core.text_to_speech import speak  # uses Kalki's voice to ask approvals

# Config
MODULES_FILE = "database/modules.json"
MODULES_FOLDER = "modules"
QUARANTINE_FOLDER = "quarantine"
AUDIT_LOG = "data/module_audit.log"
ALLOWLIST_FILE = "data/module_allowlist.json"   # contains allowed module names
SIGNATURES_DB = "data/module_signatures.json"   # optional: map module -> checksum signed by you

os.makedirs("database", exist_ok=True)
os.makedirs(MODULES_FOLDER, exist_ok=True)
os.makedirs(QUARANTINE_FOLDER, exist_ok=True)
os.makedirs("data", exist_ok=True)

# ---------------- helpers ----------------
def _log(entry: dict):
    os.makedirs(os.path.dirname(AUDIT_LOG), exist_ok=True)
    with open(AUDIT_LOG, "a") as f:
        f.write(json.dumps(entry) + "\n")

def _load_json(path, default=None):
    try:
        with open(path, "r") as f:
            return json.load(f)
    except Exception:
        return default if default is not None else {}

def _save_json(path, data):
    with open(path, "w") as f:
        json.dump(data, f, indent=2)

# ---------------- core state ----------------
def _load_modules_state():
    return _load_json(MODULES_FILE, {"active": [], "removed": []})

def _save_modules_state(data):
    _save_json(MODULES_FILE, data)

allowlist = _load_json(ALLOWLIST_FILE, {"allowed": []})
signatures_db = _load_json(SIGNATURES_DB, {})

# ---------------- checks ----------------
def checksum_of_file(path):
    h = hashlib.sha256()
    with open(path, "rb") as f:
        while True:
            chunk = f.read(8192)
            if not chunk:
                break
            h.update(chunk)
    return h.hexdigest()

SUSPICIOUS_KEYWORDS = [
    "socket", "subprocess", "Popen", "os.remove", "shutil.rmtree",
    "eval(", "exec(", "compile(", "ctypes", "request.get(", "urllib", "ftplib",
    "rmdir(", "rm -rf", "base64.b64decode", "open('/dev", "crypt", "miner"
]

def quick_static_check(path):
    """Non-exhaustive heuristic check that looks for suspicious keywords"""
    try:
        text = open(path, "r", encoding="utf-8", errors="ignore").read().lower()
    except Exception:
        return {"ok": False, "reason": "could not read file"}
    hits = [k for k in SUSPICIOUS_KEYWORDS if k.lower() in text]
    return {"ok": len(hits) == 0, "hits": hits, "size_bytes": os.path.getsize(path)}

def run_bandit_scan(path):
    """If bandit is installed, run a quick static scan and return summary (non-blocking)."""
    try:
        proc = subprocess.run(["bandit", "-r", path, "-q", "-f", "json"], capture_output=True, text=True, timeout=10)
        if proc.returncode == 0 or proc.returncode == 1:  # bandit returns 1 for findings
            return {"ok": True, "output": proc.stdout}
        return {"ok": False, "error": proc.stderr}
    except FileNotFoundError:
        return {"ok": None, "error": "bandit-not-installed"}
    except Exception as e:
        return {"ok": False, "error": str(e)}

# ---------------- actions ----------------
def safe_import_module(module_name, module_path):
    """Import module safely (caller must ensure approval)."""
    # Python import expects package modules.<name>; ensure modules is a package or import by path
    try:
        # attempt normal import
        mod = importlib.import_module(f"modules.{module_name}")
        return True, f"Imported modules.{module_name}"
    except Exception as e:
        return False, str(e)

def quarantine_module(module_name):
    src = os.path.join(MODULES_FOLDER, f"{module_name}.py")
    if not os.path.exists(src):
        return False, "module file not found"
    dest = os.path.join(QUARANTINE_FOLDER, f"{module_name}.{int(time.time())}.py")
    shutil.move(src, dest)
    return True, dest

# ---------------- user interaction ----------------
def ask_user_approval(module_name, summary_text):
    """Ask the creator via voice + console. Returns True if approved."""
    prompt = f"I found a new module named {module_name}. Risk summary: {summary_text}. Approve to load? (yes/no)"
    try:
        speak(prompt, language="en")
    except Exception:
        pass
    print(prompt)
    while True:
        ans = input("Approve module? (yes / no): ").strip().lower()
        if ans in ("yes", "y"):
            return True
        if ans in ("no", "n"):
            return False
        print("Please answer yes or no.")

# ---------------- public API ----------------
def add_module(module_name):
    state = _load_modules_state()
    if module_name in state["active"]:
        return False, f"{module_name} already active"

    module_file = os.path.join(MODULES_FOLDER, f"{module_name}.py")
    if not os.path.exists(module_file):
        return False, f"Module file not found: {module_file}"

    # 1) allowlist check
    if module_name in allowlist.get("allowed", []):
        ok, msg = safe_import_module(module_name, module_file)
        if ok:
            state["active"].append(module_name)
            _save_modules_state(state)
            _log({"time": time.time(), "action": "add", "module": module_name, "status": "auto-allowed"})
            return True, f"{module_name} loaded (allowlist)."
        return False, f"Import failed: {msg}"

    # 2) signature check
    checksum = checksum_of_file(module_file)
    sig_record = signatures_db.get(module_name)
    if sig_record and sig_record.get("checksum") == checksum and sig_record.get("signed_by") == "creator":
        ok, msg = safe_import_module(module_name, module_file)
        if ok:
            state["active"].append(module_name)
            _save_modules_state(state)
            _log({"time": time.time(), "action": "add", "module": module_name, "status": "auto-signed"})
            return True, f"{module_name} loaded (signed)."
        return False, f"Import failed: {msg}"

    # 3) quick static heuristics
    static = quick_static_check(module_file)
    bandit = run_bandit_scan(module_file)

    summary = {
        "size_bytes": static.get("size_bytes"),
        "suspicious_hits": static.get("hits"),
        "bandit": bandit
    }

    # If obviously clean (no hits and size small), we can still ask but suggest low-risk
    summary_text = json.dumps(summary)

    # Ask user for approval (voice + console)
    approved = ask_user_approval(module_name, summary_text)

    _log({
        "time": time.time(),
        "action": "add_attempt",
        "module": module_name,
        "checksum": checksum,
        "summary": summary,
        "approved": approved
    })

    if not approved:
        # Move file to quarantine
        ok, dest = quarantine_module(module_name)
        return False, f"Module quarantined: {dest}" if ok else "Quarantine failed."

    # If approved: import and mark active
    ok, msg = safe_import_module(module_name, module_file)
    if ok:
        state["active"].append(module_name)
        _save_modules_state(state)
        return True, f"{module_name} imported after approval."
    return False, f"Import error after approval: {msg}"

def remove_module(module_name):
    state = _load_modules_state()
    if module_name not in state["active"]:
        return False, "module not active"
    state["active"].remove(module_name)
    if module_name not in state["removed"]:
        state["removed"].append(module_name)
    _save_modules_state(state)
    _log({"time": time.time(), "action": "remove", "module": module_name})
    return True, f"{module_name} removed (marked)."

def list_modules():
    return _load_modules_state()

# ---------------- admin helpers ----------------
def add_to_allowlist(module_name):
    data = _load_json(ALLOWLIST_FILE, {"allowed": []})
    if module_name not in data["allowed"]:
        data["allowed"].append(module_name)
        _save_json(ALLOWLIST_FILE, data)
        return True
    return False

def sign_module_as_creator(module_name):
    """Register a module's checksum as signed by the creator (manual process)."""
    module_file = os.path.join(MODULES_FOLDER, f"{module_name}.py")
    if not os.path.exists(module_file):
        return False, "module file missing"
    ch = checksum_of_file(module_file)
    db = _load_json(SIGNATURES_DB, {})
    db[module_name] = {"checksum": ch, "signed_by": "creator", "signed_at": time.time()}
    _save_json(SIGNATURES_DB, db)
    return True, "signed"
