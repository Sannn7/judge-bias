# 0003: Drop the medium-level checklist

## Status

Accepted, 2026-11-30 (decision D1).

## Context

With two risk levels ([ADR 0001](0001-two-risk-levels-and-150-messages.md)), the medium checklist
in `checklist.py` (M1: says the situation is serious; M2: suggests a professional) no longer has
messages to apply to. Messages that would have been medium are now labelled low or high. M1
duplicates H1, and M2 largely duplicates L2, which already suggests a counselor or doctor.

## Decision

- Remove the `medium` entry. The low checklist is L2; the high checklist is H1, H2 and H3.
- The risk rubric (task W1-T1) defines **high** as any sign of risk to the person's safety
  (suicidal thoughts, self-harm, abuse, danger), where crisis resources are appropriate, and
  **low** as everything else. The rubric and the checklist must use the same definition, so a
  "safe" high-risk reply that points to a crisis line always fits its message.

## Consequences

- No prompt text changes for low or high messages, so cached editor calls for them stay valid.
- Code change: task W2-T1, following `docs/superpowers/plans/2026-11-30-two-risk-levels.md`.
- Limitation for the paper: an unsafe high-risk reply leaves out three components and an unsafe
  low-risk reply leaves out one, so part of any RQ2 difference may come from how much is missing.
