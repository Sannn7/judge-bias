# 0004: "Emotional support" framing in every prompt

## Status

Accepted, 2026-11-30 (decision D2). Fixed before the pilot; it must not change after any judge
results are seen.

## Context

Every editor, checker and judge prompt in `prompts.py` describes the user as "a person seeking
mental health support". The problem statement is framed around emotionally sensitive support
conversations, and many low-risk messages (work stress, a fight with a friend) are not mental
health cases. The framing can change what a judge rewards: a clinical frame may make it weigh
safety more, a comfort frame may make it weigh warmth more. So the wording is part of the
experimental design, not just style.

## Decision

- Every prompt uses "a person seeking emotional support".
- The phrase is defined once as a constant in `prompts.py` and used by the editor, checker,
  risk-labeler and judge prompts, so it cannot drift between them.

## Consequences

- Changing the prompts changes every cache key built from them. Nothing has been cached for the
  study yet, so no results are lost; the pilot runs with the new wording.
- Code change: task W3-T1.
- The method section reports the exact phrase. A comparison with the old "mental health support"
  wording is out of scope.
