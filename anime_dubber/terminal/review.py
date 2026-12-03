"""Review subtitle pairs and apply approved revisions."""
from __future__ import annotations

import argparse
import json
import sys

from ..application import ApplicationService
from ..core import DEFAULT_CONTEXT


def review_subtitles_command(args: argparse.Namespace) -> int:
    """Write the review report and summarize flagged cues."""
    from ..review import review_subtitles
    try:
        report_path = args.report or args.translated_srt.with_suffix(".review.json")
        report = review_subtitles(args.source_srt, args.translated_srt, report_path,
                                  language=args.target_language, source_language=args.source_language, model=args.model,
                                  context=args.context or DEFAULT_CONTEXT,
                                  glossary=json.loads(args.glossary_json) if args.glossary_json else None,
                                  audio=args.audio, asr_model=args.asr_model,
                                  max_lines=args.max_lines, sample_seconds=args.sample_seconds,
                                  focus_cues=set(args.cue) if args.cue else None,
                                  progress=lambda msg: print(msg, file=sys.stderr))
        print(json.dumps({"report": str(report_path), "total_cues": report["total_cues"],
                          "flagged_cues": report["flagged_cues"],
                          "sampled_cues": report["sampled_cues"],
                          "timing_seconds": report["timing_seconds"]}, indent=2))
        return 0
    except KeyboardInterrupt:
        print("Interrupted. Completed review suggestions are saved.", file=sys.stderr)
        return 130
    except Exception as exc:
        print(f"ERROR: {exc}", file=sys.stderr)
        return 1


def approve_review(args: argparse.Namespace, service: ApplicationService) -> int:
    """Load optional cue edits before approving a saved review."""
    try:
        revisions = json.loads(args.revisions.read_text(encoding="utf-8")) if args.revisions else {}
        print(json.dumps(service.approve_review(args.output, args.project_id, args.dub_id, revisions), indent=2))
        return 0
    except Exception as exc:
        print(f"ERROR: {exc}", file=sys.stderr)
        return 1
