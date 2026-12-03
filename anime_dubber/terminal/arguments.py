"""Command-line argument definitions."""
from __future__ import annotations

import argparse
from pathlib import Path

from .. import __version__
from ..languages import TARGET_LANGUAGES


def default_output_dir(base: Path | None = None) -> str:
    """Reuse the legacy output directory when it is the only existing job store."""
    root = base or Path.cwd()
    current = root / "DubCanvasOutput"
    legacy = root / "AnimeDubberOutput"
    if not current.exists() and legacy.is_dir():
        return str(legacy)
    return str(current)


def build_parser() -> argparse.ArgumentParser:
    """Declare the command names, option defaults, and validation shared by both entry points."""
    parser = argparse.ArgumentParser(
        prog="dubcanvas",
        description="DubCanvas command line interface",
    )
    parser.add_argument("--version", action="version", version=f"%(prog)s {__version__}")
    sub = parser.add_subparsers(dest="command", required=True)

    sub.add_parser("doctor", help="Check backend and provider availability")

    def add_job_args(p: argparse.ArgumentParser) -> None:
        """Keep analysis and dubbing options in sync across both commands."""
        p.add_argument("source", help="YouTube URL or local video path")
        p.add_argument("-o", "--output", default=default_output_dir())
        p.add_argument("--series-id", default="")
        p.add_argument("--pipeline-profile", choices=["legacy", "quality_v1"], default="legacy")
        p.add_argument("--quality-settings", type=Path, help="Quality worker/model/settings JSON file")
        p.add_argument("--target-language", choices=list(TARGET_LANGUAGES), default="en")
        p.add_argument("--source-language", default="auto", help="Source language code, or auto to detect it")
        p.add_argument("--dub-name", default="", help="Name of this dub version")
        p.add_argument(
            "--asr",
            choices=["auto", "mlx-whisper", "faster-whisper"],
            default="auto",
            help="Speech recognition backend. auto uses MLX on Apple silicon, Faster-Whisper elsewhere.",
        )
        p.add_argument("--faster-whisper-model", default="large-v3")
        p.add_argument("--mlx-whisper-model", default="mlx-community/whisper-large-v3-mlx")
        p.add_argument("--faster-whisper-device", default="auto", help="auto, cpu, or cuda")
        p.add_argument("--faster-whisper-compute-type", default="auto")
        p.add_argument(
            "--translation",
            choices=["auto", "llm", "ollama", "whisper", "cloud"],
            default="auto",
            help="auto uses MLX LLM when available, otherwise Whisper direct translation.",
        )
        p.add_argument("--asr-prompt", default="")
        p.add_argument("--asr-chunk-seconds", type=int, default=30)
        p.add_argument("--glossary", type=Path, help="Project JSON glossary file")
        p.add_argument("--context", default="")
        p.add_argument("--cloud-endpoint", default="")
        p.add_argument("--cloud-model", default="")
        p.add_argument("--allow-cloud-translation", action="store_true")
        p.add_argument("--timing-failure", choices=["needs_review", "stop"], default="needs_review")
        p.add_argument("--ollama-url", default="http://127.0.0.1:11434")
        p.add_argument("--ollama-model", default="qwen3:4b")
        p.add_argument("--llm-model", default="mlx-community/Qwen3-8B-4bit")
        p.add_argument(
            "--tts",
            choices=["auto", "chatterbox", "kokoro", "macos", "piper", "elevenlabs"],
            default="kokoro",
            help="Kokoro preset voices by default; auto prefers Kokoro, then Chatterbox and platform fallbacks.",
        )
        p.add_argument("--voice", default="")
        p.add_argument("--chatterbox-reference", default="", help="Optional voice reference clip you have permission to use")
        source_voices = p.add_mutually_exclusive_group()
        source_voices.add_argument("--auto-source-voices", action="store_true", help="Opt in to source voice cloning with Chatterbox")
        source_voices.add_argument("--no-auto-source-voices", action="store_false", dest="auto_source_voices", help="Disable source voice cloning (the default)")
        p.set_defaults(auto_source_voices=False)
        p.add_argument("--chatterbox-expressiveness", type=float, default=0.5)
        p.add_argument("--chatterbox-device", choices=["auto", "mps", "cuda", "cpu"], default="auto")
        p.add_argument("--chatterbox-standard", action="store_true", help="Use standard Chatterbox instead of Turbo")
        p.add_argument("--preserve-source-accent", action="store_true",
                       help="Disable accent-transfer mitigation when cloning a non-English voice into English")
        p.add_argument("--kokoro-voice", default="auto", help="Kokoro voice preset, e.g. af_heart or am_adam")
        p.add_argument("--piper-model", default="", help="Path to a Piper .onnx voice model")
        p.add_argument("--piper-speaker", type=int, default=-1, help="Optional Piper speaker id for multi-speaker models")
        p.add_argument("--rate", type=int, default=210)
        p.add_argument("--speaker-backend", choices=["auto", "ecapa", "acoustic"], default="auto")
        p.add_argument("--max-speakers", type=int, default=12)
        p.add_argument("--speaker-threshold", type=float, default=0.0)
        p.add_argument("--no-characters", action="store_true")
        p.add_argument("--no-resume", action="store_true")
        p.add_argument("--no-auto-review", action="store_false", dest="review_before_dub",
                       help="Skip automatic subtitle quality review")
        p.add_argument("--review-before-dub", action="store_true", dest="review_before_dub",
                       help="Run automatic subtitle quality review (the default)")
        p.add_argument("--review-model", default="mlx-community/Qwen3-14B-4bit")
        p.add_argument("--force", action="store_true")
        p.add_argument("--ducking", action="store_true")
        p.add_argument("--background-volume", type=float, default=1.0)
        p.add_argument("--dub-volume", type=float, default=1.0)
        p.add_argument("--elevenlabs-api-key", default="")
        p.add_argument("--json", action="store_true", help="Print machine-readable final result")

    run = sub.add_parser("run", help="Generate subtitles or a dub version")
    add_job_args(run)
    run.add_argument("--subtitles-only", action="store_true")

    analyze = sub.add_parser("analyze", help="Analyze characters and write the character map")
    add_job_args(analyze)

    quality_check = sub.add_parser("quality-check", help="Validate quality profile configuration without loading models")
    quality_check.add_argument("settings", type=Path)
    quality_check.add_argument("--json", action="store_true")

    caps = sub.add_parser("capabilities", help="Show detected platform/provider capabilities")
    caps.add_argument("--json", action="store_true")

    projects = sub.add_parser("jobs", aliases=["projects"], help="List saved jobs")
    projects.add_argument("-o", "--output", default=default_output_dir())
    create = sub.add_parser("new-project", help="Register a source video before processing")
    create.add_argument("source")
    create.add_argument("-o", "--output", default=default_output_dir())
    create.add_argument("--name", required=True, help="Unique project name")
    create.add_argument("--series-id", default="")
    retry = sub.add_parser("resume-dub", help="Resume a paused or failed dub in place")
    retry.add_argument("project_id")
    retry.add_argument("dub_id")
    retry.add_argument("-o", "--output", default=default_output_dir())
    retry.add_argument("--elevenlabs-api-key", default="")
    retry.add_argument("--json", action="store_true")

    approve = sub.add_parser("approve-review", help="Approve a paused dub's subtitle review and optionally apply cue edits")
    approve.add_argument("project_id")
    approve.add_argument("dub_id")
    approve.add_argument("-o", "--output", default=default_output_dir())
    approve.add_argument("--revisions", type=Path, help="Optional JSON object mapping 1-based cue numbers to approved text")

    review = sub.add_parser("review-subtitles", help="Flag suspicious cues in an existing SRT pair and optionally propose fixes with a larger local model")
    review.add_argument("source_srt", type=Path, help="Original-language SRT")
    review.add_argument("translated_srt", type=Path, help="Translated SRT with matching cue numbers")
    review.add_argument("-o", "--report", type=Path, default=None, help="JSON report path (defaults to translated SRT with .review.json suffix)")
    review.add_argument("--target-language", choices=list(TARGET_LANGUAGES), default="en")
    review.add_argument("--source-language", default="zh", help="Source language code (default: zh for existing SRT pairs)")
    review.add_argument("--context", default=None, help="Project context for model review")
    review.add_argument("--glossary-json", default=None, help="JSON object with project translation terms")
    review.add_argument("--model", default="", help="Optional MLX model for flagged cues, e.g. mlx-community/Qwen3-8B-4bit")
    review.add_argument("--audio", type=Path, help="Optional extracted dialogue WAV for a second transcription of suspect source cues")
    review.add_argument("--asr-model", default="mlx-community/whisper-large-v3-mlx")
    review.add_argument("--sample-seconds", type=float, default=0, help="Limit expensive checks to flagged cues beginning in the first N seconds (300 = five minutes)")
    review.add_argument("--max-lines", type=int, default=0, help="Review up to this many flagged cues to benchmark before a full review")
    review.add_argument("--cue", type=int, action="append", help="Run the stronger checks only on this 1-based cue; repeat for more cues")

    return parser
