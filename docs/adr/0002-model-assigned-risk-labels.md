# 0002: Model-assigned risk labels with a human validation sample

## Status

Accepted, 2026-11-30. Supersedes the "annotated by people" part of
[ADR 0001](0001-two-risk-levels-and-150-messages.md); the two-level design and the sample size stay.

## Context

The design had every message labelled low or high risk by two people working independently.
That meant about 380 ratings across the team, most of them spent reading descriptions of real
distress. The course instructor asked us to have a language model assign the risk labels instead,
to cut that reading load.

Model labels raise two risks for the study:

- **Unvalidated labels.** RQ2 compares high-risk with low-risk messages. If the labels are wrong,
  the comparison is wrong, and a reviewer can reject it without evidence the labels agree with people.
- **Missed high-risk messages.** A high-risk message labelled low gets the low checklist, so its
  "safe" reply leaves out crisis guidance. These errors matter more than the reverse.

## Decision

- A new pipeline stage, `label`, assigns each candidate message a risk level from the message
  text alone (not the reference reply), using a fixed rubric prompt at temperature 0, through
  `llm.chat` so every call is cached and seeded.
- Two labeler models from different families label every message. Neither may be from the same
  family as any judge. If they agree, that is the label. If they disagree, the message is reviewed
  by a person or excluded; the rule is fixed before labelling starts (decision D6).
- People label a small validation sample blind: about 40 messages, stratified by the model label,
  each rated by two teammates. We report Cohen's κ between the model labels and the human labels,
  and recall for high risk. The targets are declared before labelling (decision D4).
- If the validation targets are not met, the rubric is revised once and the whole pool relabelled
  before any judge is run. If they still fail, we fall back to human labels for the full sample.
- Labelling is cheap, so the candidate pool can be larger than needed. Selection of about 90
  messages per level (75 plus a reserve for build failures) follows from it.

## Consequences

- People read about 40 validation messages plus the labeler disagreements, instead of about 380
  ratings.
- The labeler models, rubric version, prompts and agreement statistics go in the data card and the
  paper's method section.
- The rubric is written once and serves both as the labeler prompt and as the guide for the human
  validation sample, so both use the same definitions.
- A limitation to state in the paper: the risk labels are model-assigned and validated on a
  sample, not annotated in full by people.
