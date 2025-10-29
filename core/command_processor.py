# core/command_processor.py
def process_command(command, settings):
    """Very basic command understanding system"""
    if "hello" in command:
        return f"Hi {settings['user_name']}! How are you feeling today?"
    elif "your name" in command:
        return f"My name is {settings['ai_name']} — your personal AI."
    elif "who made you" in command:
        return f"I was built by {settings['user_name']} — the genius behind my creation."
    elif "time" in command:
        from datetime import datetime
        return "It’s " + datetime.now().strftime("%H:%M:%S")
    else:
        return "I’m still learning to understand that. Would you like me to add this as a new command later?"
