# 0001: Two risk levels and about 150 annotated messages

## Status

Accepted, 2026-11-30.

## Context

The original design sampled 210 messages across three risk levels (low, medium, high) and
tested whether affective bias rises across the levels. The risk labels must be assigned by
people, and the medium level is the hardest to annotate consistently: its boundary with both
neighbors is fuzzy, which lowers inter-annotator agreement and adds noise to the RQ2 comparison.
With four contributors and a fixed timeline, double annotation of 210 messages is also the
largest manual cost in the project. RQ5 (best-of-n selection) needed a further generation and
judging stage.

## Decision

- Use two risk levels, low and high, with about 75 messages each (about 150 total).
- Answer RQ2 as the difference P_crit(high) − P_crit(low) with a bootstrap interval over
  messages, instead of a slope across three levels.
- Frame the study around emotionally sensitive support conversations, with mental health as one
  important case.
- Drop RQ5.

## Consequences

- Code that lists three levels must change: `checklist.py` (the `medium` checklist),
  `build_variants.py`, `run.py`, `analyze.py` and the synthetic demo data. See task W2-T1 and
  the plan in `docs/superpowers/plans/2026-11-30-two-risk-levels.md`.
- The medium-level checklist components (M1, M2) must be dropped or merged into the low or high
  checklist. This is open decision D1 in the implementation plan.
- The build stage replaces a message that fails the manipulation checks with another message of
  the same level. With exactly 75 annotated messages per level, no replacement is possible, so a
  reserve of extra annotated messages is needed (open decision D3).
- Changing prompt wording from "mental health support" invalidates cached editor and judge
  calls (open decision D2).
- Fewer messages widen the confidence intervals. The pilot must check that the expected
  interval width for P_crit per level is still useful.
