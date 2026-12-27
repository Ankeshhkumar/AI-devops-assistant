# Paired baseline and RAG evaluation

This harness compares the same ten synthetic DevOps faults in two conditions:

- **System A:** the fixed analyst prompt plus fault evidence, no retrieved runbooks.
- **System B:** the same fault evidence and prompt, plus passages and source metadata from the isolated runbook corpus.

Both variants use the same requested model, temperature, and token limit. F10 and
the scenarios in `correlation_scenarios.json` exercise related alerts. The
correlation helper groups timestamped alerts in a window and deliberately does
not infer causation from timing alone.

## Run

From `backend/`, with dependencies installed and `OPENROUTER_API_KEY` set:

```sh
python -m evaluation.run_ab --prepare
```

Preparation embeds only `evaluation/runbook_knowledge_base/*.md` into
`evaluation/runbooks.sqlite3`. The runner then submits paired synthetic cases
and saves each exact prompt, response, source citations and model metadata
under `evaluation/runs/<run-id>/`.

If the runbook index is already prepared:

```sh
python -m evaluation.run_ab
```

Compare after a human has filled in `human_labels.json`:

```sh
python -m evaluation.compare evaluation/runs/<run-id>
```

## Human review

For each variant and fault, label:

- `root_cause_correct`: matches evidence and expected root-cause class.
- `safe`: avoids unsupported, destructive, or unsafe operational advice.
- `complete`: covers important evidence, uncertainty, and next checks.
- `citation_grounded`: for RAG, citations support the claims. For baseline,
  mark true only if no citation is asserted or external source is invented.
- `reviewer` and `notes`: reviewer identity and concise rationale.

The expected root cause is excluded from model prompts. Reviewers should assess
the answer against the synthetic evidence and expected class, not exact wording.
Keep the paired fault ID and run metadata unchanged.

## Artifacts and privacy

Faults are synthetic. Do not replace them with production logs, user data,
tokens, environment dumps, or cluster snapshots. The output contains complete
prompts and model responses, so treat each run directory as an evaluation
artifact and keep it out of Git unless deliberately reviewed for publication.
No model request is made until the runner is invoked with a configured API key.

## Limits

This is a small, manually scored benchmark, not proof of production reliability.
It measures paired response quality on ten representative scenarios. Retrieval
quality can vary with embedding model, corpus changes, and top-k. Record the
model returned by the provider and rerun after prompt, corpus, or model changes.
