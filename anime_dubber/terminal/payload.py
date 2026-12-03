"""Map command-line options to the application service job schema."""
from __future__ import annotations

import argparse
import json
from pathlib import Path
from typing import Any, Dict


def _payload(args: argparse.Namespace) -> Dict[str, Any]:
    """Load optional JSON settings and group provider-specific options for the worker."""
    return {
        "pipeline_profile": args.pipeline_profile,
        "quality_settings": json.loads(args.quality_settings.read_text(encoding="utf-8")) if args.quality_settings else {},
        "source": args.source,
        "asr_prompt": args.asr_prompt, "asr_chunk_seconds": args.asr_chunk_seconds,
        "glossary": json.loads(args.glossary.read_text()) if args.glossary else {},
        "context": args.context, "timing_failure": args.timing_failure,
        "output_dir": str(Path(args.output).expanduser()),
        "series_id": args.series_id,
        "target_language": args.target_language,
        "source_language": args.source_language,
        "dub_name": args.dub_name,
        "mode": "subtitles" if getattr(args, "subtitles_only", False) else "dub",
        "asr": {
            "provider": args.asr,
            "mlx_model": args.mlx_whisper_model,
            "model": args.faster_whisper_model,
            "device": args.faster_whisper_device,
            "compute_type": args.faster_whisper_compute_type,
        },
        "translation": {
            "provider": args.translation,
            "endpoint": args.cloud_endpoint, "cloud_model": args.cloud_model,
            "consent": args.allow_cloud_translation,
            "llm_model": args.llm_model,
            "ollama_url": args.ollama_url,
            "model": args.ollama_model,
        },
        "tts": {
            "provider": args.tts,
            "fallback_voice": args.voice,
            "chatterbox_reference_audio": args.chatterbox_reference,
            "auto_voice_references": args.auto_source_voices,
            "chatterbox_expressiveness": args.chatterbox_expressiveness,
            "chatterbox_device": args.chatterbox_device,
            "chatterbox_turbo": not args.chatterbox_standard,
            "prefer_american_accent": not args.preserve_source_accent,
            "kokoro_voice": args.kokoro_voice,
            "piper_model": args.piper_model,
            "piper_speaker": args.piper_speaker,
            "rate": args.rate,
            "api_key": args.elevenlabs_api_key,
        },
        "speaker_backend": args.speaker_backend,
        "max_speakers": args.max_speakers,
        "speaker_threshold": args.speaker_threshold,
        "multi_character": not args.no_characters,
        "resume": not args.no_resume,
        "review_before_dub": args.review_before_dub,
        "review_model": args.review_model,
        "force": args.force,
        "ducking": args.ducking,
        "background_volume": args.background_volume,
        "dub_volume": args.dub_volume,
        # Legacy consumers still read these voice settings at the top level.
        "elevenlabs_api_key": args.elevenlabs_api_key,
        "chatterbox_reference_audio": args.chatterbox_reference,
        "auto_voice_references": args.auto_source_voices,
        "chatterbox_expressiveness": args.chatterbox_expressiveness,
        "chatterbox_device": args.chatterbox_device,
        "chatterbox_turbo": not args.chatterbox_standard,
        "prefer_american_accent": not args.preserve_source_accent,
        "kokoro_voice": args.kokoro_voice,
        "piper_model": args.piper_model,
        "piper_speaker": args.piper_speaker,
    }
