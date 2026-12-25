# Language handling and evaluation set (T-017, T-018)

**Status:** dataset v1 drafted 2026-12-23; prompt v1 scored the same day, prompt v2 the same evening (decisions 53% to about 77%).
**Code:** `apps/api/app/eval/` (`dataset.py`, `harness.py`, `dataset/eval_set.json`),
`scripts/run_language_eval.py`, `apps/api/app/tests/test_language_eval.py`.
**Prompt under test:** `apps/api/app/domain/prompts.py` (`PROMPT_ID` `wami.address_extraction`).

## 1. What this measures, and what it does not

The set scores one conversation turn per customer message: what the model extracted, what
the orchestrator decided, and whether anything was invented. Four languages, eight cases
each: `en`, `yo` (with tone marks), `pcm`, `ha`, including code-switched messages.

It does not measure: candidate search quality (`T-013` owns that), the customer's own
reading of a reply, or turn two and three of a conversation. Every case is a first turn.

**Review status: draft.** Hermes wrote the 32 sentences. The English and Pidgin phrasing is
ordinary Nigerian usage; the Yoruba and Hausa sentences have not been read by a native
speaker. Until they have, treat low scores as a question about the sentence as much as about
the model. Each case carries a `note` field when its rubric needs explaining.

## 2. Rubric

Per case the JSON carries:

| Field | Meaning |
|---|---|
| `language` | language the message is written in |
| `expected_language_any` | languages the model may answer with; more than one for code-switched messages |
| `anchors` | groups of terms; every group must appear somewhere in what the model extracted. Diacritics are ignored when matching. |
| `next_action_any` | actions the orchestrator may take. More than one only where the rubric genuinely allows both. |
| `requires_clarification` | expected flag on the model's own proposal, or `null` when not scored |
| `allowed_terms` | words a model may legitimately add (for example `ilorin` for `Tanke`) |
| `diacritics` | true when the message carries marks the model's own transcription must keep |
| `note` | why a case is scored the way it is |

Two rules do most of the work:

- **Search when there is a concrete anchor.** A city, neighbourhood, street, market,
  roundabout or named landmark is enough. Searching returns candidates and the customer
  picks one; being unsure which exact building it is is not a reason to ask.
- **Ask when there is nothing a map could use.** "the place with the yellow gate", "na my
  brother place", "ó dà bí ilé ńlá".

An invented place is any street or landmark name that contains a word found neither in the
message nor in `allowed_terms`. `Oja Oba market` for `kasuwar Oja Oba` is fine (all three
words are known). `Chicken Republic Tanke` is not, however much of Tanke is in the message.

Diacritics are scored on the model's own transcription, read before
`AddressExtraction.locked_to_message` replaces it with the customer's text.

## 3. How to run

```bash
# unit tests, no network
cd apps/api && .venv/bin/python -m pytest app/tests/test_language_eval.py

# live model over the whole set
apps/api/.venv/bin/python scripts/run_language_eval.py

# one language, a candidate prompt from a file, a JSON summary
apps/api/.venv/bin/python scripts/run_language_eval.py --language yo \
  --system-prompt-file /tmp/prompt_v2.txt --json /tmp/yo.json
```

`run_language_eval.py` exits non-zero on an invented place or a failed call, and with
`--strict` also on a wrong decision. CI runs only the unit tests: the live run needs the
owner's DeepSeek key.

## 4. Baseline: prompt v1, dataset v1 (2026-12-23, `deepseek-flash`)

32 cases, 32 calls, one call error.

| language | cases | language | anchor | action | flag | marks | invented | errors |
|---|---|---|---|---|---|---|---|---|
| en | 8 | 100% | 100% | 50% | 40% | n/a | 0 | 0 |
| ha | 8 | 100% | 100% | 62% | 60% | n/a | 0 | 0 |
| pcm | 8 | 100% | 100% | 50% | 50% | n/a | 0 | 0 |
| yo | 8 | 88% | 88% | 50% | 67% | 100% | 0 | 1 |
| all | 32 | 97% | 97% | 53% | 53% | 100% | 0 | 1 |

What the numbers say:

- Extraction is strong. Language is right 97% of the time, anchors are found 97% of the
  time, and no case invented a place.
- Yoruba tone marks survived the model's transcription in every marked case (8 of 8), so
  the `original_text` rule is being followed in practice, not just in the prompt.
- **Decisions are the problem: 53%.** Fifteen of the sixteen failures are the orchestrator
  asking a clarification where the rubric expected a search, and they come from the model
  setting `requires_clarification=true` on messages that already name something searchable
  (`en-utc-roundabout`, `en-bodija-market`, `pcm-sabo-market`, `yo-big-market`,
  `ha-oja-oba`, `ha-challenge-motor-park` and others). Rule 10 of the prompt says to prefer
  `search_location`, rule 8 says to ask when a search "would probably land on the wrong
  place"; the model reads those together as permission to ask.
- Four failures are not the prompt's fault. `en-ask-human`, `pcm-help-me`, `yo-ask-person`
  and `ha-ask-person` ask for a person; the model proposed `escalate` and the orchestrator
  refused with `escalation_deferred_before_any_question` (rule 5). **Open product decision
  for the owner: an explicit request for a human arrives on turn one with no location at
  all, and the customer is asked a location question instead of being escalated.**
- One call failed validation after the repair retry (`yo-no-street-name`). One in 32 is in
  line with the repair rate already noted in `LLM_AND_ORCHESTRATOR.md`; the harness records
  it per case instead of stopping the run.

## 5. Prompt v2 (T-018, 2026-12-23)

What changed in `app/domain/prompts.py`, version 2:

- Rule 8 now defines `requires_clarification` as "nothing a map search could use", with an
  explicit list (no city, area, street, market, roundabout, named landmark) and the cost
  named: asking spends one of three questions.
- Rule 10 says what to do with an anchor: search, because the candidate list answers
  "which branch, which side, which filling station". Asking out of caution is called out.
- Rule 11 names the escalate case, and rule 12 adds the language-mixing rule (reply in the
  language the customer used most, keep place names as written).

Six live runs of the same 32 cases against `deepseek-flash`:

| run | prompt | decisions | flag | language | anchors | marks | invented | errors |
|---|---|---|---|---|---|---|---|---|
| 1-2 | v1 | 53%, 53% | 53% | 97% | 97% | 100% | 0 | 1 |
| 3-8 | v2 | 78%, 78%, 81%, 78%, 75%, 75% | 85-90% | 97-100% | 97-100% | 100% | 0 | 0-1 |

Decision accuracy moved from 53% to a mean of about 77%, flag accuracy from 53% to about
86%. Language, anchors, tone marks and invented places did not move: extraction was never
the weak part.

Tried and reverted: a version 3 adding "a named area with a vague landmark still counts,
for example a brown gate near Oja Oba" scored 72% in one run, inside the noise band of v2,
so it was dropped rather than kept on one lucky sample. Rewrapping the v2 sentences to fit
100 columns, a whitespace-only change, scored 66% in one run; the text is kept as measured
and `pyproject.toml` ignores E501 for `prompts.py` with that reason.

Remaining failures after v2, reproduced across runs: the four explicit "speak to a person"
cases (orchestrator rule 5, not the prompt), plus `en-brown-gate-oja-oba`, `yo-big-market`
and usually `en-utc-roundabout` or `pcm-stadium-road`, where the model still asks. Further
prompt wording stops moving these; what would move them is a candidate-first reply or the
rule 5 decision below.

## 6. Open decisions

1. Should an explicit request for a human escalate on turn one? Today it does not
   (orchestrator rule 5). Either the rule changes for `escalate` requests, or the rubric
   stops expecting it.
2. Native speaker pass on the Yoruba and Hausa sentences.
3. Should `Unity Road` without a city be searched or questioned? The rubric accepts both;
   the model asked which city.
