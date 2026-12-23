"""Language handling evaluation for the extraction and conversation prompts.

The dataset is versioned JSON in ``app/eval/dataset/eval_set.json``. The harness scores a
model's answer against the rubric in each case and reports per-language rates. Nothing in
here calls the network: the runner takes any ``LLMProvider``, so unit tests drive it with
the scripted fake provider and the live run is a separate script.
"""

from app.eval.dataset import EvalCase, EvalDataset, load_dataset
from app.eval.harness import CaseOutcome, EvalReport, evaluate, score_case

__all__ = [
    "CaseOutcome",
    "EvalCase",
    "EvalDataset",
    "EvalReport",
    "evaluate",
    "load_dataset",
    "score_case",
]
