"""Validate the quality profile before loading its models."""
from __future__ import annotations

import argparse
import json
import sys

from ..quality_models import options, setup_issues


def quality_check(args: argparse.Namespace) -> int:
    """Report configuration issues and signal failure to shell callers."""
    try:
        q = options(json.loads(args.settings.read_text(encoding="utf-8")))
        issues = setup_issues(q)
        print(json.dumps({"ready_for_smoke_test": not issues, "hardware_verified": False,
                          "issues": issues, "models": q["models"]}, indent=2))
        return 1 if issues else 0
    except (ValueError, OSError) as exc:
        print(str(exc), file=sys.stderr)
        return 1
