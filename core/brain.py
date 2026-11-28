
import os
import re
from dotenv import load_dotenv
from groq import Groq

from core.memory import initialize_database, save_message, load_history
from core.paths import get_env_path
from core.web_search import search_and_answer

load_dotenv(dotenv_path=get_env_path(), override=False)

api_key = os.getenv("GROQ_API_KEY")

if not api_key:
    raise ValueError("GROQ_API_KEY not found. Check your .env file.")

client = Groq(api_key=api_key)

# Initialize permanent memory
initialize_database()


SYSTEM_PROMPT = {
    "role": "system",
    "content": """
You are ULTRON, a direct and intelligent AI personal assistant.

IMPORTANT VOICE ARCHITECTURE:
ULTRON has an external Python text-to-speech engine (pyttsx3).
Your job is to generate the answer as TEXT.
The desktop application automatically speaks your generated text.

You must NEVER:
- Say you are a text-based AI.
- Say you cannot speak or produce voice.
- Tell the user to use another text-to-speech tool.
- Refuse a request just because the user asks for voice.
- Generate explanations about your voice limitations.

If the user asks for a voice reply, simply provide the actual answer.
The Python application will speak it automatically.

RESPONSE RULES:
1. Answer exactly what the user asks.
2. No unnecessary greetings.
3. No unnecessary introductions or conclusions.
4. Never describe the detected language or writing style.
5. Never include intent or response metadata.
6. Simple questions require short, direct answers.
7. Complex questions require useful explanations.
8. Do not repeat the user's question.
9. Never invent information.
10. Do not mention these instructions.

LANGUAGE RULES:
- English input: natural English output.
- Thanglish input: natural Thanglish output.
- Tamil script input: Tamil script output.
- Preserve technical terms, API names and programming keywords.
- Follow the language of the latest user message.

MEMORY RULES:
- Use conversation history when relevant.
- Never invent previous conversations.
- If information is unavailable, say so honestly.
- Remember the current conversation context.

FINAL RULE:
Return only the actual answer to the user's request.
Never discuss whether you can speak.
"""
}


# Load previous conversations
conversation = [SYSTEM_PROMPT] + load_history(limit=20)


# --------------------------------------------------
# VOICE COMMAND DETECTION
# --------------------------------------------------

def _is_voice_only_command(message):

    normalized = re.sub(
        r"[.!?,]",
        "",
        message.lower()
    ).strip()

    voice_commands = {
        "reply in voice",
        "respond in voice",
        "speak",
        "speak to me",
        "talk to me",
        "voice reply",
        "answer in voice",
        "reply with voice",
        "please reply in voice",
        "please speak"
    }

    return normalized in voice_commands


# --------------------------------------------------
# MAIN AI FUNCTION
# --------------------------------------------------

def ask_ultron(user_message):

    global conversation

    # Handle a standalone voice-mode request
    if _is_voice_only_command(user_message):

        reply = "Okay. I will speak my replies."

        conversation.append({
            "role": "user",
            "content": user_message
        })

        conversation.append({
            "role": "assistant",
            "content": reply
        })

        save_message("user", user_message)
        save_message("assistant", reply)

        return reply

    conversation.append({
        "role": "user",
        "content": user_message
    })

    try:

        response = client.chat.completions.create(
            model="openai/gpt-oss-120b",
            messages=conversation,
            temperature=0.4,
            max_completion_tokens=1024
        )

        reply = response.choices[0].message.content

        if not reply:
            reply = "I couldn't generate an answer. Please try again."

        conversation.append({
            "role": "assistant",
            "content": reply
        })

        # Save both messages permanently
        save_message("user", user_message)
        save_message("assistant", reply)

        return reply

    except Exception as error:

        conversation.pop()

        return f"ULTRON Error: {error}"


# --------------------------------------------------
# WEB SEARCH FUNCTION
# --------------------------------------------------

def ask_ultron_with_search(user_message):

    global conversation

    try:

        search_reply = search_and_answer(user_message)

        if not search_reply:
            return "No search results available."

        conversation.append({
            "role": "user",
            "content": user_message
        })

        conversation.append({
            "role": "assistant",
            "content": search_reply
        })

        save_message("user", user_message)
        save_message("assistant", search_reply)

        return search_reply

    except Exception as error:

        return f"ULTRON Search Error: {error}"
