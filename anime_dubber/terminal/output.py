"""Render service events and diagnostic reports in the terminal."""
from __future__ import annotations

import sys

from ..application import AppEvent, ApplicationService


def _print_event(event: AppEvent) -> None:
    """Render progress in place and suppress internal download markers."""
    if event.event == "progress":
        fraction = event.data.get("fraction")
        title = event.data.get("title", "Working")
        if isinstance(fraction, (int, float)):
            print(f"\r{title}: {fraction * 100:5.1f}%", end="", flush=True)
        return

    if event.event == "log":
        message = str(event.data.get("message", ""))
        if message.startswith("__DOWNLOAD_PROGRESS__|"):
            return
        print(message)
    elif event.event == "error":
        print(f"ERROR: {event.data.get('message', 'Unknown error')}", file=sys.stderr)


def _doctor(service: ApplicationService) -> int:
    """Print individual backend checks and return the process status."""
    report = service.system_check()
    caps = report["capabilities"]
    p = caps["platform"]
    print(f"Platform: {p['system']} {p['machine']} · Python {p['python']}")
    for check in report["checks"]:
        mark = "✓" if check["ok"] else "✗"
        print(f"{mark} {check['name']}: {check['detail']}")
    note = caps["current_pipeline"]["note"]
    print(f"\nCurrent engine: {caps['current_pipeline']['engine']}")
    print(note)
    return 0 if report["ok"] else 1
