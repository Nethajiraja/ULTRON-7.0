
import pyttsx3
import re
import json
import logging
import threading
import queue

from core.paths import get_data_dir

try:
    import pythoncom
except ImportError:
    pythoncom = None


logger = logging.getLogger("ultron.voice")

# --------------------------------------------------
# ULTRON VOICE SETTINGS
# --------------------------------------------------

DEFAULT_RATE = 165
DEFAULT_VOLUME = 1.0

SETTINGS_FILE = get_data_dir() / "voice_settings.json"

voice_lock = threading.RLock()

voice_settings = {
    "voice_id": None,
    "rate": DEFAULT_RATE,
    "volume": DEFAULT_VOLUME
}

# One dedicated speech queue for the entire application
speech_queue = queue.Queue()

_worker_thread = None
_worker_lock = threading.Lock()


# --------------------------------------------------
# LOAD AND SAVE SETTINGS
# --------------------------------------------------

def _load_settings():
    global voice_settings

    try:
        if SETTINGS_FILE.exists():
            with open(SETTINGS_FILE, "r", encoding="utf-8") as file:
                saved = json.load(file)

            voice_settings["voice_id"] = saved.get("voice_id")
            voice_settings["rate"] = int(
                saved.get("rate", DEFAULT_RATE)
            )
            voice_settings["volume"] = float(
                saved.get("volume", DEFAULT_VOLUME)
            )

    except Exception as error:
        logger.error("Voice settings load error: %s", error)


def _save_settings():
    try:
        SETTINGS_FILE.parent.mkdir(
            parents=True,
            exist_ok=True
        )

        with open(SETTINGS_FILE, "w", encoding="utf-8") as file:
            json.dump(
                voice_settings,
                file,
                indent=4
            )

    except Exception as error:
        logger.error("Voice settings save error: %s", error)


_load_settings()


# --------------------------------------------------
# COM INITIALIZATION
# --------------------------------------------------

def _ensure_com_init():
    if pythoncom is not None:
        try:
            pythoncom.CoInitialize()
        except Exception as error:
            logger.debug("COM initialization: %s", error)


# --------------------------------------------------
# CLEAN TEXT BEFORE SPEAKING
# --------------------------------------------------

def clean_text(text):
    text = str(text)

    # Remove Markdown links
    text = re.sub(
        r'\[([^\]]+)\]\([^)]+\)',
        r'\1',
        text
    )

    # Remove URLs
    text = re.sub(
        r'https?://\S+',
        '',
        text
    )

    # Remove Markdown formatting
    text = re.sub(
        r'[*_#`]',
        '',
        text
    )

    return text.strip()


# --------------------------------------------------
# GET AVAILABLE WINDOWS VOICES
# --------------------------------------------------

def get_voices():
    voice_engine = None

    try:
        _ensure_com_init()

        voice_engine = pyttsx3.init()

        available_voices = voice_engine.getProperty(
            "voices"
        )

        voices = []

        for voice in available_voices:
            voices.append({
                "id": voice.id,
                "name": voice.name,
                "gender": getattr(
                    voice,
                    "gender",
                    "unknown"
                )
            })

        return voices

    except Exception as error:
        logger.error("Get voices error: %s", error)
        return []

    finally:
        if voice_engine is not None:
            try:
                voice_engine.stop()
            except Exception:
                pass


# --------------------------------------------------
# SELECT VOICE
# --------------------------------------------------

def set_voice(voice_id):
    try:
        available_voices = get_voices()

        valid_ids = [
            voice["id"]
            for voice in available_voices
        ]

        if voice_id not in valid_ids:
            return False

        with voice_lock:
            voice_settings["voice_id"] = voice_id
            _save_settings()

        return True

    except Exception as error:
        logger.error("Set voice error: %s", error)
        return False


# --------------------------------------------------
# CHANGE SPEAKING SPEED
# --------------------------------------------------

def set_rate(rate):
    try:
        rate = max(
            80,
            min(250, int(rate))
        )

        with voice_lock:
            voice_settings["rate"] = rate
            _save_settings()

        return True

    except Exception as error:
        logger.error("Set rate error: %s", error)
        return False


# --------------------------------------------------
# CHANGE VOLUME
# --------------------------------------------------

def set_volume(volume):
    try:
        volume = max(
            0.0,
            min(1.0, float(volume))
        )

        with voice_lock:
            voice_settings["volume"] = volume
            _save_settings()

        return True

    except Exception as error:
        logger.error("Set volume error: %s", error)
        return False


# --------------------------------------------------
# GET CURRENT SETTINGS
# --------------------------------------------------

def get_voice_settings():
    with voice_lock:
        return voice_settings.copy()


# --------------------------------------------------
# DEDICATED SPEECH WORKER
# --------------------------------------------------

def _speech_worker():
    """
    This thread owns the pyttsx3 engine.
    All speech requests are processed here,
    one after another.
    """

    _ensure_com_init()

    voice_engine = None

    try:
        voice_engine = pyttsx3.init()

        logger.info("ULTRON voice engine initialized")

        while True:

            task = speech_queue.get()

            if task is None:
                speech_queue.task_done()
                break

            text, completed = task

            try:
                # Read latest settings
                with voice_lock:
                    settings = voice_settings.copy()

                voice_engine.setProperty(
                    "rate",
                    settings["rate"]
                )

                voice_engine.setProperty(
                    "volume",
                    settings["volume"]
                )

                if settings["voice_id"]:
                    voice_engine.setProperty(
                        "voice",
                        settings["voice_id"]
                    )

                # Speak the complete response
                voice_engine.say(text)
                voice_engine.runAndWait()

                logger.info("Speech completed")

            except Exception as error:

                logger.error(
                    "Speech playback error: %s",
                    error
                )

                # Recover the engine if playback fails
                try:
                    voice_engine.stop()
                except Exception:
                    pass

                try:
                    voice_engine = pyttsx3.init()
                except Exception as restart_error:
                    logger.error(
                        "Voice engine restart failed: %s",
                        restart_error
                    )

            finally:
                completed.set()
                speech_queue.task_done()

    except Exception as error:
        logger.exception(
            "Voice worker failed: %s",
            error
        )

    finally:
        if voice_engine is not None:
            try:
                voice_engine.stop()
            except Exception:
                pass


# --------------------------------------------------
# START VOICE WORKER
# --------------------------------------------------

def _start_worker():

    global _worker_thread

    with _worker_lock:

        if (
            _worker_thread is None
            or not _worker_thread.is_alive()
        ):

            _worker_thread = threading.Thread(
                target=_speech_worker,
                name="ULTRON-Voice-Worker",
                daemon=True
            )

            _worker_thread.start()


# --------------------------------------------------
# SPEAK
# --------------------------------------------------

def speak(text):
    """
    Send every response to the dedicated voice thread.
    Wait until the current response finishes speaking.
    """

    text = clean_text(text)

    if not text:
        return

    try:
        _start_worker()

        completed = threading.Event()

        speech_queue.put(
            (text, completed)
        )

        # Wait until this response has finished
        completed.wait()

    except Exception as error:
        logger.error(
            "Voice error: %s",
            error
        )


# --------------------------------------------------
# PREVIEW SELECTED VOICE
# --------------------------------------------------

def preview_voice():
    speak(
        "Hello! I am ULTRON. "
        "Your voice settings are working."
    )
