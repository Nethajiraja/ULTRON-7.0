
import subprocess
import webbrowser
from datetime import datetime


def handle_system_command(message):
    command = message.lower().strip()

    # Open applications
    apps = {
        "open calculator": ["calc.exe"],
        "open notepad": ["notepad.exe"],
        "open file explorer": ["explorer.exe"],
        "open paint": ["mspaint.exe"],
    }

    for phrase, app_command in apps.items():
        if command == phrase:
            subprocess.Popen(app_command)
            return f"Opening {phrase.replace('open ', '')}."

    # Browser
    if command == "open chrome":
        subprocess.Popen(
            ["cmd", "/c", "start", "", "chrome"],
            shell=False
        )
        return "Opening Google Chrome."

    # Websites
    if command == "open youtube":
        webbrowser.open("https://www.youtube.com")
        return "Opening YouTube."

    if command == "open google":
        webbrowser.open("https://www.google.com")
        return "Opening Google."

    # Date and time
    if command in ("what time is it", "current time"):
        return "The current time is " + datetime.now().strftime("%I:%M %p")

    if command in ("what is today's date", "today's date"):
        return "Today's date is " + datetime.now().strftime("%d %B %Y")

    return None
