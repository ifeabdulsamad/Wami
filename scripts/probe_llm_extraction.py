#!/usr/bin/env python
"""Live probe: real model, real descriptions, no database.

Run from the repo root once the key is in apps/api/.env:

    apps/api/.venv/bin/python scripts/probe_llm_extraction.py

It prints, for each sample, what the model extracted and what the orchestrator decided.
Nothing is stored, no route is called, and no coordinate is ever requested: the schema has
nowhere to put one. Exits non-zero if any decision breaks a rule.
"""

from __future__ import annotations

import asyncio
import os
import sys
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parent.parent
API_DIR = REPO_ROOT / "apps" / "api"
sys.path.insert(0, str(API_DIR))
os.chdir(API_DIR)

from app.core.config import get_settings  # noqa: E402
from app.domain.next_actions import NextAction  # noqa: E402
from app.domain.orchestrator import TurnContext, run_turn  # noqa: E402
from app.integrations.llm.providers.deepseek import DeepSeekProvider  # noqa: E402

SAMPLES: list[tuple[str, str, str]] = [
    (
        "pcm",
        "my house dey behind the filling station for Tanke",
        "my house dey behind the filling station for Tanke",
    ),
    (
        "pcm",
        "Abeg, na the place wey get yellow gate o",
        "Abeg, na the place wey get yellow gate o",
    ),
    (
        "yo",
        "Ilé mi wà lẹ́yìn ọjà ọba",
        "Ilé mi wà lẹ́yìn ọjà ọba",
    ),
    (
        "en",
        "Flat 4, opposite the old market, GRA Ilorin",
        "Flat 4, opposite the old market, GRA Ilorin",
    ),
    (
        "en",
        "Green Valley Restaurant, Tanke, Ilorin",
        "Green Valley Restaurant, Tanke, Ilorin",
    ),
]


async def main() -> int:
    settings = get_settings()
    if not settings.llm_api_key:
        print("LLM_API_KEY is not set in apps/api/.env")
        return 2

    provider = DeepSeekProvider(
        api_key=settings.llm_api_key,
        base_url=settings.llm_base_url or None,
        model=settings.llm_model or None,
        timeout_s=settings.llm_timeout_seconds,
        max_tokens=700,
    )
    print(f"provider={provider.name} model={provider.model} base={provider._base_url}")
    vocabulary = {action.value for action in NextAction}
    failures = 0

    for label, description, message in SAMPLES:
        context = TurnContext(
            conversation_state="EXTRACTING",
            original_description=description,
            language=label,
        )
        plan = await run_turn(provider, context=context, message=message)
        extraction = plan.extraction

        print("\n" + "=" * 72)
        print(f"[{label}] {message}")
        print(f"  model_used={plan.model_used} fallback={plan.fallback_used} "
              f"repair_attempts={plan.repair_attempts} latency_ms={plan.latency_ms}")
        print(f"  reason={plan.reason}")
        if plan.repair_problem:
            print(f"  first_problem={plan.repair_problem}")
        print(f"  next_action={plan.next_action} state={plan.conversation_state} "
              f"path={' -> '.join(plan.state_path) or '-'}")
        print(f"  reply={plan.customer_response!r}")
        print(f"  clarifications_asked={plan.clarifications_asked}")

        if extraction is not None:
            address = extraction.structured_address
            print(f"  language={extraction.language} confidence={extraction.confidence}")
            print(f"  city={address.city!r} neighbourhood={address.neighbourhood!r} "
                  f"street={address.street!r} requires_clarification={extraction.requires_clarification}")
            print(f"  landmarks={[landmark.name for landmark in address.landmarks]}")
            print(f"  directions={address.directions}")
            print(f"  missing={extraction.missing_information} searchable={address.is_searchable()}")
            print(f"  original_text_locked={extraction.original_text == message}")

        checks = {
            "action in vocabulary": str(plan.next_action) in vocabulary,
            "no coordinate field": not any(
                key in plan.__dict__
                for key in ("latitude", "longitude", "lat", "lng", "coordinates", "gps")
            ),
            "reply non-empty": bool(plan.customer_response.strip()),
        }
        for name, ok in checks.items():
            print(f"  check {name}: {'ok' if ok else 'FAILED'}")
            if not ok:
                failures += 1

    print("\n" + "=" * 72)
    print(f"samples={len(SAMPLES)} failures={failures}")
    return 1 if failures else 0


if __name__ == "__main__":
    raise SystemExit(asyncio.run(main()))
