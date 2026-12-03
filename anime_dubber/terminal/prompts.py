"""Interactive video, language, and speech-provider prompts."""
from __future__ import annotations

import getpass
import os
from pathlib import Path
from urllib.parse import urlsplit


def choose(prompt: str, options: list[str], default: str = "") -> str:
    """Accept a numbered choice or its label, retrying until the answer is valid."""
    print(prompt)
    print("  ".join(f"{i}. {label}" for i, label in enumerate(options, 1)))
    while True:
        answer = input(f"Choice [{default}]: " if default else "Choice: ").strip().casefold() or default
        for i, label in enumerate(options, 1):
            if answer in {str(i), label.casefold()}:
                return label
        print("Enter a listed number or choice.")


def video_source() -> str:
    """Accept an HTTP video URL or resolve an existing local file."""
    while True:
        source = input("Video file or video URL: ").strip().strip("\"'")
        url = urlsplit(source)
        if url.scheme in {"http", "https"} and url.hostname:
            return source
        path = Path(source).expanduser()
        if path.is_file():
            return str(path.resolve())
        print("Enter an existing file or an HTTP(S) video URL.")


def voice_settings(language: str) -> dict:
    """Collect only the settings used by the selected voice provider."""
    engines = ["kokoro", "chatterbox", "piper", "macos", "elevenlabs", "auto"]
    if language != "en":
        engines = ["chatterbox", "elevenlabs", "auto"]
    engine = choose("Voice engine", engines, engines[0])
    tts = {"provider": engine}
    if engine == "kokoro":
        tts["kokoro_voice"] = input("Kokoro preset (e.g. af_heart, am_adam) [auto]: ").strip() or "auto"
    elif engine == "piper":
        while True:
            model = Path(input("Piper .onnx model file: ").strip().strip("\"'")).expanduser()
            if model.is_file():
                tts["piper_model"] = str(model.resolve())
                break
            print("Choose an existing Piper model file.")
    elif engine == "macos":
        tts["fallback_voice"] = input("macOS voice [system default]: ").strip()
    elif engine == "elevenlabs":
        tts["api_key"] = os.environ.get("ELEVENLABS_API_KEY") or getpass.getpass("ElevenLabs API key: ")
        voice = input("ElevenLabs voice ID [default]: ").strip()
        if voice:
            tts["voice_id"] = voice
    elif engine == "chatterbox":
        reference = input("Optional reference audio file [skip]: ").strip().strip("\"'")
        if reference:
            path = Path(reference).expanduser()
            if not path.is_file():
                raise ValueError("Reference audio file does not exist.")
            tts["chatterbox_reference_audio"] = str(path.resolve())
    return tts
