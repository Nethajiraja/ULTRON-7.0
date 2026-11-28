
import speech_recognition as sr
import sounddevice as sd
import numpy as np


def listen():
    try:
        sample_rate = 16000
        duration = 7

        print("ULTRON: Listening... Speak clearly!")

        # Record microphone audio
        recording = sd.rec(
            int(duration * sample_rate),
            samplerate=sample_rate,
            channels=1,
            dtype="int16"
        )

        sd.wait()

        audio_bytes = recording.tobytes()

        audio_data = sr.AudioData(
            audio_bytes,
            sample_rate,
            2
        )

        recognizer = sr.Recognizer()

        print("ULTRON: Recognizing speech...")

        # Try English recognition first
        try:
            text = recognizer.recognize_google(
                audio_data,
                language="en-IN"
            )

            print("You:", text)
            return text

        except sr.UnknownValueError:
            print("ULTRON: Trying Tamil speech recognition...")

        # Try Tamil recognition if English fails
        try:
            text = recognizer.recognize_google(
                audio_data,
                language="ta-IN"
            )

            print("You (Tamil speech):", text)
            return text

        except sr.UnknownValueError:
            print("ULTRON: Speech not recognized.")
            return None

    except sr.RequestError as error:
        print("ULTRON: Internet or recognition error:", error)
        return None

    except Exception as error:
        print("ULTRON Error:", error)
        return None
