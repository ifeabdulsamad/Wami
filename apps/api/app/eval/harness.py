"""Score a model's answers against the language evaluation set.

Pure scoring lives in ``score_case`` so a unit test can hand it a proposal and a plan.
``evaluate`` drives a provider through the dataset; it works with the scripted fake
provider in tests and with DeepSeek in the live run.
"""

from __future__ import annotations

import unicodedata
from collections.abc import Sequence
from dataclasses import dataclass, field
from typing import Any

from app.domain.location_extraction import AddressExtraction, Language, TurnProposal
from app.domain.next_actions import NextAction
from app.domain.orchestrator import TurnContext, TurnPlan, plan_turn
from app.domain.prompts import PROMPT_ID, PROMPT_VERSION, SYSTEM_PROMPT, build_turn_prompt
from app.eval.dataset import EvalCase, EvalDataset
from app.integrations.llm.base import LLMError, LLMMessage, LLMProvider


def normalise(text: str) -> str:
    """Lowercase, strip diacritics, collapse punctuation and whitespace.

    ``Ọjà Ọbà`` and ``Oja Oba`` must compare equal, because the database stores ASCII
    place names while the customer may type tone marks.
    """
    decomposed = unicodedata.normalize("NFD", text.lower())
    without_marks = "".join(char for char in decomposed if not unicodedata.combining(char))
    cleaned = "".join(char if char.isalnum() else " " for char in without_marks)
    return " ".join(cleaned.split())


def diacritic_chars(text: str) -> set[str]:
    """The characters in ``text`` that carry a diacritic, lowercased."""
    return {
        char.lower()
        for char in unicodedata.normalize("NFC", text)
        if unicodedata.normalize("NFD", char) != char
    }


def extracted_values(extraction: AddressExtraction) -> list[tuple[str, str]]:
    """Every place value the model produced, as (field, text) pairs."""
    address = extraction.structured_address
    values: list[tuple[str, str]] = []
    for name in ("state", "city", "neighbourhood", "street"):
        value = getattr(address, name)
        if value:
            values.append((name, value))
    for landmark in address.landmarks:
        values.append(("landmark", landmark.name))
    for direction in address.directions:
        values.append(("direction", direction))
    return values


@dataclass(frozen=True)
class CaseOutcome:
    """What one case scored, and enough detail to see why."""

    case_id: str
    language: str
    next_action: str
    language_correct: bool
    anchors_found: bool
    decision_correct: bool
    clarification_flag_correct: bool | None
    diacritics_preserved: bool | None
    invented_places: tuple[str, ...] = ()
    error: str | None = None

    @property
    def clean(self) -> bool:
        """True when nothing was invented and no call failed."""
        return not self.invented_places and self.error is None


def score_case(case: EvalCase, proposal: AddressExtraction, plan: TurnPlan) -> CaseOutcome:
    """Score one model answer.

    ``proposal`` is the model's own answer, before the orchestrator replaced anything, so
    the transcription it returned is what the diacritics check looks at.
    """
    values = extracted_values(proposal)
    haystack = " ".join(normalise(text) for _, text in values)
    message_normalised = normalise(case.message)

    anchors_found = all(
        any(normalise(term) in haystack for term in group) for group in case.anchors
    )

    allowed = [normalise(term) for term in case.allowed_terms]
    invented: list[str] = []
    for name, value in values:
        if name not in {"street", "landmark"}:
            continue
        normalised = normalise(value)
        if not normalised or normalised in message_normalised:
            continue
        # A value is legitimate when every word in it already comes from the message or
        # from an accepted term. "Oja Oba market" passes for a message that said
        # "kasuwar Oja Oba" (kasuwa = market, allowed). "Chicken Republic Tanke" does not,
        # even though Tanke is allowed: the brand is the invention.
        known = set(message_normalised.split())
        for term in allowed:
            known.update(term.split())
        if set(normalised.split()) <= known:
            continue
        invented.append(value)

    if case.diacritics:
        marks = diacritic_chars(case.message)
        diacritics_preserved: bool | None = marks.issubset(diacritic_chars(proposal.original_text))
    else:
        diacritics_preserved = None

    if case.requires_clarification is None:
        flag_correct: bool | None = None
    else:
        flag_correct = proposal.requires_clarification == case.requires_clarification

    return CaseOutcome(
        case_id=case.id,
        language=case.language.value,
        next_action=plan.next_action.value,
        language_correct=Language(proposal.language) in case.expected_language_any,
        anchors_found=anchors_found,
        decision_correct=plan.next_action in case.next_action_any,
        clarification_flag_correct=flag_correct,
        diacritics_preserved=diacritics_preserved,
        invented_places=tuple(invented),
    )


@dataclass
class EvalReport:
    """The whole run: one outcome per case plus the metadata of what produced it."""

    dataset_id: str
    dataset_version: str
    prompt_id: str
    prompt_version: str
    provider: str | None
    model: str | None
    outcomes: list[CaseOutcome] = field(default_factory=list)

    def _summary_for(self, outcomes: Sequence[CaseOutcome]) -> dict[str, Any]:
        total = len(outcomes)

        def rate(count: int) -> float:
            return round(count / total, 3) if total else 0.0

        def optional_rate(values: list[bool | None]) -> float | None:
            scored = [value for value in values if value is not None]
            if not scored:
                return None
            return round(sum(1 for value in scored if value) / len(scored), 3)

        return {
            "cases": total,
            "language_correct": rate(sum(1 for item in outcomes if item.language_correct)),
            "anchors_found": rate(sum(1 for item in outcomes if item.anchors_found)),
            "decision_correct": rate(sum(1 for item in outcomes if item.decision_correct)),
            "clarification_flag_correct": optional_rate(
                [item.clarification_flag_correct for item in outcomes]
            ),
            "diacritics_preserved": optional_rate(
                [item.diacritics_preserved for item in outcomes]
            ),
            "cases_with_invented_places": sum(1 for item in outcomes if item.invented_places),
            "errors": sum(1 for item in outcomes if item.error is not None),
        }

    def summary(self) -> dict[str, Any]:
        """Overall rates plus one block per language, ready to print or store as JSON."""
        by_language: dict[str, Any] = {}
        languages = sorted({item.language for item in self.outcomes})
        for language in languages:
            subset = [item for item in self.outcomes if item.language == language]
            by_language[language] = self._summary_for(subset)
        return {
            "dataset_id": self.dataset_id,
            "dataset_version": self.dataset_version,
            "prompt_id": self.prompt_id,
            "prompt_version": self.prompt_version,
            "provider": self.provider,
            "model": self.model,
            "overall": self._summary_for(self.outcomes),
            "by_language": by_language,
        }

    def failures(self) -> list[CaseOutcome]:
        """Cases that missed a decision, missed an anchor, invented a place or errored."""
        return [
            item
            for item in self.outcomes
            if item.error
            or not item.decision_correct
            or not item.anchors_found
            or item.invented_places
        ]

    def format_report(self) -> str:
        """A plain text table for a terminal or a PR comment."""
        data = self.summary()
        lines = [
            f"dataset {data['dataset_id']} v{data['dataset_version']}, "
            f"prompt {data['prompt_id']} v{data['prompt_version']}",
            f"provider {data['provider']} model {data['model']}",
            "",
            f"{'language':<10}{'cases':>6}{'lang':>8}{'anchor':>8}{'action':>8}"
            f"{'flag':>8}{'marks':>8}{'invent':>8}{'err':>6}",
        ]

        def row(name: str, block: dict[str, Any]) -> str:
            def as_pct(value: float | None) -> str:
                return "n/a" if value is None else f"{value * 100:.0f}%"

            return (
                f"{name:<10}{block['cases']:>6}{as_pct(block['language_correct']):>8}"
                f"{as_pct(block['anchors_found']):>8}{as_pct(block['decision_correct']):>8}"
                f"{as_pct(block['clarification_flag_correct']):>8}"
                f"{as_pct(block['diacritics_preserved']):>8}"
                f"{block['cases_with_invented_places']:>8}{block['errors']:>6}"
            )

        for language, block in data["by_language"].items():
            lines.append(row(language, block))
        lines.append(row("all", data["overall"]))
        lines.append("")
        problems = self.failures()
        if not problems:
            lines.append("no failures")
        else:
            lines.append(f"failures ({len(problems)}):")
            for item in problems:
                reasons: list[str] = []
                if item.error:
                    reasons.append(f"error={item.error}")
                if not item.decision_correct:
                    reasons.append(f"action={item.next_action}")
                if not item.anchors_found:
                    reasons.append("anchor missing")
                if item.invented_places:
                    reasons.append("invented=" + ", ".join(item.invented_places))
                lines.append(f"  {item.case_id}: {'; '.join(reasons)}")
        return "\n".join(lines)


async def evaluate(
    provider: LLMProvider,
    dataset: EvalDataset,
    *,
    system_prompt: str = SYSTEM_PROMPT,
) -> EvalReport:
    """Run every case through one provider and score the answers.

    Sequential on purpose: small sets, and a rate limit hit mid-run would make the two
    halves of the report incomparable.
    """
    report = EvalReport(
        dataset_id=dataset.dataset_id,
        dataset_version=dataset.version,
        prompt_id=PROMPT_ID,
        prompt_version=PROMPT_VERSION,
        provider=getattr(provider, "name", None),
        model=getattr(provider, "model", None),
    )

    for case in dataset.cases:
        messages = [
            LLMMessage(role="system", content=system_prompt),
            LLMMessage(
                role="user",
                content=build_turn_prompt(
                    original_description=case.message,
                    message=case.message,
                    language=case.language.value,
                ),
            ),
        ]
        context = TurnContext(
            conversation_state="COLLECTING_ADDRESS",
            original_description=case.message,
            language=case.language.value,
        )
        try:
            result = await provider.generate_structured(messages, TurnProposal)
        except LLMError as error:
            report.outcomes.append(
                CaseOutcome(
                    case_id=case.id,
                    language=case.language.value,
                    next_action="none",
                    language_correct=False,
                    anchors_found=False,
                    decision_correct=False,
                    clarification_flag_correct=None,
                    diacritics_preserved=None,
                    error=error.code,
                )
            )
            continue

        proposal = result.data
        plan = plan_turn(context, proposal.locked_to_message(case.message))
        report.outcomes.append(score_case(case, proposal, plan))

    return report


def describe_next_actions() -> str:
    """Every action the rubric may ask for, for a report header or a docs check."""
    return ", ".join(action.value for action in NextAction)
