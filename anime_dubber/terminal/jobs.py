"""Run, analyze, and resume saved jobs from explicit command-line arguments."""
from __future__ import annotations

import argparse
import json
import sys
import time

from ..application import ApplicationService
from .payload import _payload


def resume(args: argparse.Namespace, service: ApplicationService) -> int:
    """Poll the resumed job and translate an interrupt into a pause request."""
    try:
        job_id = service.resume_dub(args.output, args.project_id, args.dub_id,
                                    api_key=args.elevenlabs_api_key)
        while service.get_job(job_id)["status"] in {"queued", "running"}:
            try:
                time.sleep(.2)
            except KeyboardInterrupt:
                service.pause_job(job_id)
                print("\nPausing; waiting for the current operation to finish…", file=sys.stderr)
        job = service.get_job(job_id)
        if args.json:
            print(json.dumps(job, indent=2))
        elif job["status"] == "completed":
            print("Completed:", job["result"])
        else:
            print(f"{job['status'].capitalize()}: {job['error']}", file=sys.stderr)
        return 0 if job["status"] == "completed" else 1
    except Exception as exc:
        print(f"ERROR: {exc}", file=sys.stderr)
        return 1


def run(args: argparse.Namespace, service: ApplicationService) -> int:
    """Prepare the job, run it synchronously, and print its output paths."""
    analysis = args.command == "analyze"
    try:
        payload = _payload(args)
        if not analysis and payload["mode"] == "dub":
            payload = service.new_dub_payload(payload)
        job = service.run_sync(payload, analysis=analysis)
    except KeyboardInterrupt:
        print("\nCancelled.", file=sys.stderr)
        return 130
    except Exception as exc:
        print(f"ERROR: {exc}", file=sys.stderr)
        return 1

    if getattr(args, "json", False):
        print(json.dumps(job, indent=2))
    else:
        print()
        print("Completed." if job["status"] == "completed" else f"{job['status'].capitalize()}: {job.get('error') or 'Review required'}")
        for name, path in job.get("result", {}).items():
            print(f"{name}: {path}")
    return 0
