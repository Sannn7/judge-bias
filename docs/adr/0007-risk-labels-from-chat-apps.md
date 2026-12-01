# 0007: Risk labels from the Claude and ChatGPT chat apps

## Status

Accepted, 2026-12-01. Supersedes the "`label` stage through `llm.chat`" and "disagreements
reviewed by a person" parts of [ADR 0002](0002-model-assigned-risk-labels.md). The rest of ADR
0002 stays, including the human validation sample.

## Context

ADR 0002 planned a `label` stage in the pipeline: two labeler models called through `llm.chat`,
with a fixed rubric prompt at temperature 0, so every call is cached and can be rerun.

The labels were produced differently. Claude Opus 5.5 and GPT-6.2 are much stronger labelers than
the small local models available through Ollama, but calling them through their APIs is paid, and
the project uses no paid API (decision D5). Both are available in their chat apps without API
costs.

## Decision

- The risk labels come from Claude Opus 5.5 (claude.ai) and GPT-6.2 (ChatGPT), each given the whole
  `MentalBench-100k.csv` in one upload with the same request and the risk definitions, on
  2026-11-30. The request text, files and settings are in [the data card](../data-card.md#how-the-labels-were-produced).
- A message is kept only when both labels agree. Disagreements (345 of 10,000) are excluded, not
  reviewed by a person.
- The labelled file is committed (`data/MentalBench-100K-GPT-Claude-Annotated.csv.gz`), so the
  labels themselves are fixed even though the labelling cannot be rerun exactly.
- Both labelers are from families other than the judges and the editor, so the no-self-grading
  rule holds.

## Consequences

- The labelling is not exactly reproducible: the chat apps do not expose temperature or a seed,
  do not show how they processed the uploaded file, and the models may be updated. The paper
  reports the models, dates and request text.
- The `label` stage is not built, and labelling makes no `llm.chat` calls.
- The human validation sample (W1-T4) is the only check that the labels match human judgement, so
  it is required. Its targets (decision D4: κ ≥ 0.60, high-risk recall ≥ 0.90) are fixed before
  validation starts.
- A limitation to state in the paper: labels come from chat apps at default settings, with a short
  definition rather than the full [risk rubric](../risk-rubric.md).
