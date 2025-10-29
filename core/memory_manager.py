# core/memory_manager.py
import os
import json

MEMORY_FILE = "data/short_memory.json"
os.makedirs("data", exist_ok=True)

def initialize_memory():
    if not os.path.exists(MEMORY_FILE):
        with open(MEMORY_FILE, "w") as f:
            json.dump({"recent_commands": []}, f)

def remember_command(command):
    data = load_memory()
    data["recent_commands"].append(command)
    if len(data["recent_commands"]) > 10:
        data["recent_commands"] = data["recent_commands"][-10:]
    save_memory(data)

def load_memory():
    with open(MEMORY_FILE, "r") as f:
        return json.load(f)

def save_memory(data):
    with open(MEMORY_FILE, "w") as f:
        json.dump(data, f, indent=4)

def show_recent_commands():
    data = load_memory()
    return data.get("recent_commands", [])
