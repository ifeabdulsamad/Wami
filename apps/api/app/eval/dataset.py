"""The versioned language evaluation set and its shape.

One JSON file, one version string, and a pydantic model that refuses a malformed case
before a model call is wasted on it.
"""

from __future__ import annotations

import json
from pathlib import Path

from pydantic import BaseModel, Field, field_validator, model_validator

from app.domain.location_extraction import Language
from app.domain.next_actions import NextAction

DATASET_PATH = Path(__file__).resolve().parent / "dataset" / "eval_set.json"

MIN_CASES_PER_LANGUAGE = 6


class EvalCase(BaseModel):
    """One customer message plus the rubric its answer is scored against."""

    id: str = Field(min_length=3, max_length=80)
    language: Language
    message: str = Field(min_length=2, max_length=500)
    expected_language_any: list[Language] = Field(min_length=1)
    anchors: list[list[str]] = Field(default_factory=list)
    next_action_any: list[NextAction] = Field(min_length=1)
    requires_clarification: bool | None = None
    allowed_terms: list[str] = Field(default_factory=list)
    diacritics: bool = False
    note: str | None = None

    @field_validator("anchors")
    @classmethod
    def _each_group_has_a_term(cls, value: list[list[str]]) -> list[list[str]]:
        for group in value:
            if not group or any(not term.strip() for term in group):
                raise ValueError("each anchor group needs at least one non-empty term")
        return value

    @model_validator(mode="after")
    def _message_is_not_empty(self) -> EvalCase:
        if not self.message.strip():
            raise ValueError(f"case {self.id} has an empty message")
        return self


class EvalDataset(BaseModel):
    """The whole evaluation set, with the metadata a report needs to be quotable."""

    dataset_id: str
    version: str
    created: str
    review_status: str
    review_note: str
    cases: list[EvalCase] = Field(min_length=1)

    @model_validator(mode="after")
    def _ids_are_unique(self) -> EvalDataset:
        ids = [case.id for case in self.cases]
        duplicates = sorted({case_id for case_id in ids if ids.count(case_id) > 1})
        if duplicates:
            raise ValueError(f"duplicate case ids: {', '.join(duplicates)}")
        return self

    def count_by_language(self) -> dict[str, int]:
        counts: dict[str, int] = {language.value: 0 for language in Language}
        for case in self.cases:
            counts[case.language.value] = counts.get(case.language.value, 0) + 1
        return counts


def load_dataset(path: Path | None = None) -> EvalDataset:
    """Load and validate the dataset. Raises on a malformed or thin dataset."""
    source = path or DATASET_PATH
    payload = json.loads(source.read_text(encoding="utf-8"))
    dataset = EvalDataset.model_validate(payload)

    counts = dataset.count_by_language()
    thin = {name: count for name, count in counts.items() if count < MIN_CASES_PER_LANGUAGE}
    if thin:
        raise ValueError(
            "dataset is thin: every supported language needs at least "
            f"{MIN_CASES_PER_LANGUAGE} cases, missing {thin}"
        )
    return dataset
