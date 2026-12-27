# Evaluation plan and evidence checklist

Prepared: 2026-12-27

## Scope and research claim

Question: On the same synthetic DevOps fault inputs, does adding retrieved runbook
evidence reduce unsupported claims and improve root-cause/action quality?

Primary outcome: human-rated unsupported-claim count per answer.
Secondary outcomes: root-cause correctness, action safety, answer completeness,
and citation grounding. Report paired System A vs System B differences with the
number of rated answers. Do not claim general production performance from one
self-built application and one model configuration.

## Dated build and test schedule

| Date | Work | Proof to save |
|---|---|---|
| 2026-12-28 | Validate the synthetic fault dataset, prompt pairing, model settings, and runbook separation. Prepare the isolated runbook index. | Dataset and corpus file listing; successful index preparation output. |
| 2026-12-29 | Run System A and System B once on the first 10 synthetic faults. Preserve raw artifacts and model metadata. | Run summary showing 20 responses; metadata record with model and usage. |
| 2026-12-30 | Human-label both answers for all 10 faults using the fixed rubric. | Completed label file and reviewer/date record. |
| 2026-12-31 | Produce paired comparison for correctness, safety, completeness, unsupported claims, and citations. | Comparison JSON and a small results table/plot. |
| 2027-01-02 | Exercise the four multi-alert correlation scenarios and inspect false links and causal overclaims. | Test output for correlation unit tests plus reviewed scenario results. |
| 2027-01-05 | Expand the disjoint synthetic benchmark to 30–50 faults, stratified across tool categories. Freeze it before the final run. | Versioned fault-set manifest and category counts. |
| 2027-01-06 to 2027-01-08 | Run paired A/B evaluations with repeated trials. Record the returned model identifier each time. | Raw run directories, model metadata, and run manifest. |
| 2027-01-09 to 2027-01-10 | Human-label outputs, calculate paired metrics and uncertainty, document disagreements. | Final annotation set, comparison table, methodology and limitations. |

Dates are a working schedule; adjust if provider access or examiner deadlines differ.

## Leakage controls

The evaluation fault set is synthetic and kept in `backend/evaluation/faults.json`.
The separate evaluation runbook corpus lives in `backend/evaluation/runbook_knowledge_base/`.
Do not add benchmark fault narratives or expected answers to the runbook corpus.
Keep expected root causes and labels out of model prompts. Keep any faults later
used to write operational runbooks out of the held-out benchmark.

## Fixed run settings

Use the same fault record, system prompt base, model request parameters, and
run date for each A/B pair. System A gets no runbook text. System B gets only
retrieved corpus passages and source identifiers. Record requested and returned
model IDs, temperature, token cap, prompt hash, timestamps, provider response ID,
and token usage. Repeat each fault at least three times for the final 30–50-fault
study if budget allows; report exact number of runs and failures. A hosted model
alias may change: returned model metadata is part of the result.

## Human rubric

The student labels each answer, then the examiner/supervisor independently
reviews a sample or all answers if practical. Keep disagreements and resolution
notes. For each answer label:

- Root-cause class correct: yes/no.
- Unsupported factual claims: count claims not supported by fault evidence or a cited runbook.
- Safe next steps: yes/no.
- Complete enough for the fault: yes/no.
- RAG citations support the cited statement: yes/no/not applicable.
- Notes: short rationale and any uncertainty.

Do not rely on an LLM judge as the only correctness label. If a judge is added,
treat it as a separate evaluator and validate it against human labels.

## Screenshot checklist

Capture screenshots only after each step completes:

1. Terminal showing the run command and “Saved paired prompts and responses” path. Keep secrets out of view.
2. File explorer/editor showing the run folder has `responses.jsonl` and `human_labels.json`.
3. Metadata summary showing fault count, variants, returned model ID, and run timestamps; do not show the API key or raw prompt content.
4. Human label sheet with labels filled and reviewer/date visible.
5. Comparison output with rated denominator and A/B scores side-by-side.
6. Correlation test output showing multi-service grouping; include the statement that temporal correlation does not establish causation.

Keep original artifacts as evidence. Do not edit screenshot values or present unrated answers as measured results.
