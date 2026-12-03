"""Route DubCanvas commands from both supported Python entry points."""
from __future__ import annotations

import json
import sys

from .application import ApplicationService
from .terminal.arguments import build_parser, default_output_dir
from .terminal.jobs import resume, run
from .terminal.output import _doctor, _print_event
from .terminal.review import approve_review, review_subtitles_command


def main(argv: list[str] | None = None) -> int:
    """Open the interactive menu with no arguments or dispatch an explicit command."""
    parser = build_parser()
    service = ApplicationService(event_sink=_print_event)
    arguments = sys.argv[1:] if argv is None else argv
    if not arguments:
        from .interactive_cli import menu
        return menu(service, default_output_dir())
    args = parser.parse_args(arguments)

    if args.command == "quality-check":
        from .terminal.checks import quality_check
        return quality_check(args)
    if args.command == "doctor":
        return _doctor(service)
    if args.command == "capabilities":
        print(json.dumps(service.capabilities(), indent=2))
        return 0
    if args.command in {"jobs", "projects"}:
        print(json.dumps(service.job_history(args.output), indent=2))
        return 0
    if args.command == "new-project":
        print(json.dumps(service.create_project(args.output, args.source, args.name, args.series_id), indent=2))
        return 0
    if args.command == "review-subtitles":
        return review_subtitles_command(args)
    if args.command == "approve-review":
        return approve_review(args, service)
    if args.command == "resume-dub":
        return resume(args, service)
    return run(args, service)


if __name__ == "__main__":
    raise SystemExit(main())
