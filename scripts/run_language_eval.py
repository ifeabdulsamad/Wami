#!/usr/bin/env python
"""Live language evaluation: the real model over the versioned eval set.

Run from the repo root once the key is in apps/api/.env:

    apps/api/.venv/bin/python scripts/run_language_eval.py
    apps/api/.venv/bin/python scripts/run_language_eval.py --language yo --json /tmp/yo.json
    apps/api/.venv/bin/python scripts/run_language_eval.py --system-prompt-file /tmp/prompt_v2.txt

Nothing is stored and no route is called. The model never receives a coordinate field to
fill in, and the harness counts any it somehow emits. Exits non-zero when a case
invented a place, when a call failed, or (with --strict) when any decision was wrong.
"""

from __future__ import annotations

import argparse
import asyncio
import json
import os
import sys
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parent.parent
API_DIR = REPO_ROOT / "apps" / "api"
sys.path.insert(0, str(API_DIR))
os.chdir(API_DIR)

from app.core.config import get_settings  # noqa: E402
from app.domain.prompts import PROMPT_VERSION, SYSTEM_PROMPT  # noqa: E402
from app.eval import evaluate, load_dataset  # noqa: E402
from app.integrations.llm.providers.deepseek import DeepSeekProvider  # noqa: E402


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="Run the Wami language evaluation set.")
    parser.add_argument("--dataset", type=Path, default=None, help="alternative dataset JSON")
    parser.add_argument("--language", default=None, help="only score one language (en|yo|pcm|ha)")
    parser.add_argument("--limit", type=int, default=None, help="only score the first N cases")
    parser.add_argument("--json", type=Path, default=None, help="write the summary JSON here")
    parser.add_argument(
        "--system-prompt-file",
        type=Path,
        default=None,
        help="score a candidate prompt from a file instead of the one in the code",
    )
    parser.add_argument(
        "--strict",
        action="store_true",
        help="exit non-zero on a wrong decision as well as on invented places or errors",
    )
    return parser.parse_args()


async def main() -> int:
    args = parse_args()
    settings = get_settings()
    if not settings.llm_api_key:
        print("LLM_API_KEY is not set in apps/api/.env")
        return 2

    dataset = load_dataset(args.dataset)
    cases = list(dataset.cases)
    if args.language:
        cases = [case for case in cases if case.language.value == args.language]
    if args.limit:
        cases = cases[: args.limit]
    if not cases:
        print("no cases selected")
        return 2
    dataset = dataset.model_copy(update={"cases": cases}, deep=True)

    system_prompt = SYSTEM_PROMPT
    label = f"prompt {PROMPT_VERSION}"
    if args.system_prompt_file:
        system_prompt = args.system_prompt_file.read_text(encoding="utf-8")
        label = f"candidate prompt {args.system_prompt_file.name}"

    provider = DeepSeekProvider(
        api_key=settings.llm_api_key,
        base_url=settings.llm_base_url or None,
        model=settings.llm_model or None,
        timeout_s=settings.llm_timeout_seconds,
        max_tokens=700,
    )
    print(f"running {len(cases)} cases with {label} against {provider.model}")
    report = await evaluate(provider, dataset, system_prompt=system_prompt)
    print()
    print(report.format_report())

    summary = report.summary()
    if args.json:
        args.json.write_text(json.dumps(summary, indent=2), encoding="utf-8")
        print(f"\nsummary written to {args.json}")

    invented = sum(len(item.invented_places) for item in report.outcomes)
    errors = summary["overall"]["errors"]
    wrong = sum(1 for item in report.outcomes if not item.decision_correct)
    print(f"\ninvented places: {invented}, call errors: {errors}, wrong decisions: {wrong}")

    if invented or errors:
        return 1
    if args.strict and wrong:
        return 1
    return 0


if __name__ == "__main__":
    raise SystemExit(asyncio.run(main()))
