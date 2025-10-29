import os
import shutil
from datetime import datetime

BACKUP_DIR = "backups"

def create_backup():
    """Creates a backup of critical files before update."""
    if not os.path.exists(BACKUP_DIR):
        os.makedirs(BACKUP_DIR)
    timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
    backup_path = os.path.join(BACKUP_DIR, f"kalki_backup_{timestamp}")
    os.makedirs(backup_path)

    for folder in ["core", "config"]:
        if os.path.exists(folder):
            shutil.copytree(folder, os.path.join(backup_path, folder))
    return backup_path

def rollback_system():
    """Restores the most recent backup."""
    if not os.path.exists(BACKUP_DIR):
        print("[Rollback] ⚠️ No backups found!")
        return
    latest_backup = sorted(os.listdir(BACKUP_DIR))[-1]
    backup_path = os.path.join(BACKUP_DIR, latest_backup)
    print(f"[Rollback] ♻️ Restoring from {backup_path}...")
    for folder in ["core", "config"]:
        src = os.path.join(backup_path, folder)
        if os.path.exists(src):
            shutil.rmtree(folder, ignore_errors=True)
            shutil.copytree(src, folder)
    print("[Rollback] ✅ Rollback complete.")
