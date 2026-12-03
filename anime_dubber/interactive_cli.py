"""Terminal prompts for creating and resuming a single saved job."""
from __future__ import annotations

import getpass
import os
import time
from pathlib import Path
from urllib.parse import urlsplit

from .application import ApplicationService
from .languages import TARGET_LANGUAGES


def choose(prompt: str, options: list[str], default: str = "") -> str:
    print(prompt)
    print("  ".join(f"{i}. {label}" for i, label in enumerate(options, 1)))
    while True:
        answer = input(f"Choice [{default}]: " if default else "Choice: ").strip().casefold() or default
        for i, label in enumerate(options, 1):
            if answer in {str(i), label.casefold()}:
                return label
        print("Enter a listed number or choice.")


def video_source() -> str:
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


def watch(service: ApplicationService, run: str, job_id: str) -> int:
    print(f"Job ID: {job_id}\nPress Ctrl+C to pause and save progress.", flush=True)
    while True:
        try:
            job = service.get_job(run)
            if job["ended_at"]:
                break
            time.sleep(.15)
        except KeyboardInterrupt:
            if service.pause_job(run):
                print("\nPausing. Waiting for the current operation to stop…", flush=True)
    print(f"{job['status'].capitalize()} · {job_id}")
    if job["status"] == "completed":
        for path in job["result"].values():
            print(path)
        return 0
    if job["error"]:
        print(job["error"])
    print(f"To continue, open DubCanvas in this directory and choose Resume with ID {job_id}.")
    return 0 if job["status"] == "paused" else 1


def menu(service: ApplicationService, root: str) -> int:
    try:
        while True:
            operation = choose("DubCanvas — choose an operation", ["Create new", "Resume", "List jobs", "Exit"])
            if operation == "Exit":
                return 0
            rows = service.job_history(root)
            if operation in {"List jobs", "Resume"}:
                if operation == "Resume":
                    rows = [r for r in rows if len(r["dubs"]) == 1 and
                            r["dubs"][0]["status"] in {"failed", "paused", "cancelled"}]
                for row in rows:
                    print(f"{row['project_id']}  {row['name']}  {row['status']}")
                if not rows:
                    print(f"No {'resumable ' if operation == 'Resume' else ''}jobs in {root}.")
                if operation == "List jobs" or not rows:
                    continue
                job_id = input("Job ID to resume: ").strip()
                row = next((item for item in rows if item["project_id"] == job_id), None)
                if row is None:
                    print("Choose an ID from the resumable jobs.")
                    continue
                dub = row["dubs"][0]
                key = ""
                if dub["config"].get("elevenlabs_api_key") == "<redacted>":
                    key = os.environ.get("ELEVENLABS_API_KEY") or getpass.getpass("ElevenLabs API key: ")
                run = service.resume_dub(row["output_dir"], job_id, dub["id"], api_key=key)
                return watch(service, run, job_id)

            taken = {r["name"].strip().casefold() for r in rows}
            while True:
                name = input("Unique job name: ").strip()
                if name and name.casefold() not in taken:
                    break
                print("Enter a nonempty name that is not already in use.")
            source = video_source()
            output = choose("Generate which output?", ["SRT", "Dub", "Both"], "Both").lower()
            language = choose("Target language", list(TARGET_LANGUAGES), "en")
            settings = {"dub_name": name, "source": source, "requested_output": output,
                        "output_dir": root, "target_language": language}
            if output != "srt":
                settings["tts"] = voice_settings(language)
            started = service.start_named_job(settings)
            return watch(service, started["job_id"], started["project_id"])
    except (EOFError, KeyboardInterrupt):
        print("\nLeaving DubCanvas.")
        return 0
    except (ValueError, OSError, RuntimeError) as exc:
        print(f"Error: {exc}")
        return 1
