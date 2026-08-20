# ============================================================
# VOICE I/O (mock interview)
#
# Text-to-speech (gTTS) and speech-to-text (SpeechRecognition's
# free Google Web Speech recognizer). Both are free, no API key
# required, and are completely separate services from the
# Gemini/Groq LLM providers - using them won't affect or be
# affected by the LLM rate limits.
#
# HONEST LIMITATIONS:
# - Both use unofficial free endpoints (not paid, documented
#   APIs) - they can occasionally be slower or rate-limited
#   under heavy use, though this is independent of the LLM
#   quotas. If STT fails, the caller should let the student type
#   their answer instead rather than blocking the interview.
# - gTTS requires internet access (calls Google Translate's TTS
#   endpoint) but needs no signup/key.
# - speech_recognition's recognize_google() also requires
#   internet and no key, but is rate-limited for heavy/production
#   use - fine for a demo/classroom volume of requests.
# ============================================================

import io
import os
import tempfile
import wave

from gtts import gTTS
import speech_recognition as sr


def synthesize_speech(text: str) -> str:
    """
    Converts text to speech and saves it as an MP3 in a temp file.
    Returns the file path, or None if synthesis fails (caller should
    fall back to text-only silently rather than blocking the flow).
    """
    if not text or not text.strip():
        return None

    try:
        tts = gTTS(text=text, lang="en")
        output_path = os.path.join(tempfile.gettempdir(), f"tts_{os.urandom(4).hex()}.mp3")
        tts.save(output_path)
        return output_path
    except Exception as error:
        print(f"[voice] TTS synthesis failed (falling back to text-only): {error}")
        return None


def assemble_wav_from_chunks(chunks: list, sample_rate: int = 24000, channels: int = 1) -> bytes:
    """
    Chainlit's @cl.on_audio_chunk hands over raw PCM byte chunks one
    at a time. This assembles them into a proper in-memory WAV file
    (with header) that speech_recognition can read.
    """
    buffer = io.BytesIO()
    with wave.open(buffer, "wb") as wav_file:
        wav_file.setnchannels(channels)
        wav_file.setsampwidth(2)  # 16-bit PCM
        wav_file.setframerate(sample_rate)
        wav_file.writeframes(b"".join(chunks))
    return buffer.getvalue()


def transcribe_audio(wav_bytes: bytes) -> str:
    """
    Transcribes WAV audio bytes to text. Returns an empty string
    (not an exception) on failure, so callers can gracefully prompt
    the student to type their answer instead.
    """
    if not wav_bytes:
        return ""

    recognizer = sr.Recognizer()
    try:
        with sr.AudioFile(io.BytesIO(wav_bytes)) as source:
            audio_data = recognizer.record(source)
        return recognizer.recognize_google(audio_data)
    except sr.UnknownValueError:
        print("[voice] Could not understand audio.")
        return ""
    except sr.RequestError as error:
        print(f"[voice] STT service error: {error}")
        return ""
    except Exception as error:
        print(f"[voice] Unexpected transcription error: {error}")
        return ""
