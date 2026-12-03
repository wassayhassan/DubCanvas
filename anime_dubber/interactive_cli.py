"""Terminal prompts for creating and resuming a single saved job."""
from __future__ import annotations

import getpass
import os
import time


from .application import ApplicationService
from .languages import TARGET_LANGUAGES
from .terminal.prompts import choose, video_source, voice_settings


def watch(service: ApplicationService, run: str, job_id: str) -> int:
    """Wait for the worker to finish saving before reporting a paused job."""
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
    """Route interactive create, list, and resume operations in the selected job store."""
    try:
        while True:
            operation = choose("DubCanvas — choose an operation", ["Create new", "Resume", "List jobs", "Exit"])
            if operation == "Exit":
                return 0
            rows = service.job_history(root)
            if operation in {"List jobs", "Resume"}:
                # Older stores can contain multiple dubs under one project ID.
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
                # Saved settings redact credentials, so resume must acquire a fresh key.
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
