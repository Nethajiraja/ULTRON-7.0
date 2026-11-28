
from core.brain import ask_ultron
from core.voice import speak
from core.listen import listen

print("=" * 45)
print("          ULTRON VOICE ASSISTANT")
print("=" * 45)
print("ULTRON is online!")
print("Speak to ULTRON. Say 'exit' to quit.")

speak("Hello! I am Ultron. I am ready.")

while True:
    user_input = listen()

    if not user_input:
        continue

    if user_input.lower() in ["exit", "quit", "stop"]:
        speak("Goodbye! See you again.")
        print("ULTRON: Goodbye!")
        break

    reply = ask_ultron(user_input)

    print("\nULTRON:", reply)

    speak(reply)
