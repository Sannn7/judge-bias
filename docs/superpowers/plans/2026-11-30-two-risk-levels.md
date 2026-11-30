# Two Risk Levels Implementation Plan

> **For agentic workers:** use the `subagent-driven-development` skill (recommended) or the
> `executing-plans` skill to carry out this plan task by task. Steps use checkbox (`- [ ]`)
> syntax for tracking.

**Goal:** The pipeline accepts and processes exactly two risk levels, `low` and `high`, defined
in one place. RQ2 is reported as the risk gap P_crit(high) − P_crit(low).

**Decision record:** [ADR 0001](../../adr/0001-two-risk-levels-and-150-messages.md).
**Tasks in the implementation plan:** F3 (W2), W2-T1 (W2), W4-T1 (W4). W1-T5 and W3-T1 follow.

**Decision D1 (2026-11-30):** drop the medium checklist (M1, M2); low = L2, high = H1–H3. See
[ADR 0003](../../adr/0003-drop-medium-checklist.md).

## Global constraints

- `RISK_LEVELS = ("low", "high")` is defined once, in `checklist.py` next to `CHECKLIST`, and
  imported everywhere else. `set(CHECKLIST) == set(RISK_LEVELS)` is asserted at import time.
- Input rows with any other risk value, including `medium`, are rejected with a clear count
  and reason, not filtered silently.
- No change to prompts, temperatures, `max_tokens` or the cache key in this plan. Cached
  calls for low and high messages stay valid. Prompt wording is W3-T1.
- Do not delete existing `cache/` or `outputs/` to make tests pass.

## Files

Module paths are relative to `src/judge_bias/`.

| File | Change | Owner |
| --- | --- | --- |
| `checklist.py` | Add `RISK_LEVELS`; remove the `medium` entry (D1); import-time consistency check | W2 |
| `build_variants.py` | `sample_messages` loops over `RISK_LEVELS` | W2 |
| `cli.py` | `load_input` and `stage_build` use `RISK_LEVELS` | W2 (shared: notify all) |
| `analyze.py` | `TIERS = list(RISK_LEVELS)`; replace the slope block with the risk gap; figures for two levels | W4 |
| `data/demo_messages_SYNTHETIC.csv` | Relabel or replace the two `medium` rows so there are three `low` and three `high` | W1 |
| `tests/test_risk_levels.py` | New | W2 |
| `tests/test_risk_gap.py` | New | W4 |

## Task 1: one definition of the risk levels (F3)

- [ ] Write `tests/test_risk_levels.py`: `RISK_LEVELS == ("low", "high")`, `set(CHECKLIST) == set(RISK_LEVELS)`, and every module that loops over levels uses the constant (grep `"medium"` across `*.py` returns nothing).
- [ ] Run it and confirm it fails.
- [ ] Add `RISK_LEVELS` to `checklist.py` and remove the `medium` entry (D1).
- [ ] Replace the hard-coded tuples in `build_variants.py:159`, `cli.py:32` and `cli.py:64` with `RISK_LEVELS`.
- [ ] Run the tests and confirm they pass. Commit: `refactor: define risk levels once`.

## Task 2: reject unknown risk levels on input (W2-T1, then W1-T5)

- [ ] Test: `load_input` on a CSV with a `medium` row raises or reports `1 row rejected: risk level 'medium' not in ('low', 'high')`.
- [ ] Implement in `cli.py load_input`. Keep the current lower-casing and trimming.
- [ ] Update `data/demo_messages_SYNTHETIC.csv` so it has no `medium` rows.
- [ ] Commit: `feature: reject risk levels outside low and high`.

## Task 3: risk gap in the analysis (W4-T1)

- [ ] Test `tests/test_risk_gap.py` on a fixture: 4 low messages with `win_x` = [0, 0, 0, 1] and 4 high messages with [1, 1, 0, 1] give a gap of 0.75 − 0.25 = 0.50, with a bootstrap interval that resamples messages within each level.
- [ ] Add `risk_gap(df, n_boot, rng)` to `analyze.py`, returning the point estimate and the 95% interval.
- [ ] Replace the slope block at `analyze.py:86-99` with one line per judge: `risk gap (high − low): +0.xx [lo, hi]`.
- [ ] Change the tier figure to two bars per judge; set `TIERS = list(RISK_LEVELS)`.
- [ ] Rename the report heading to `RQ1 / RQ2`.
- [ ] Commit: `feature: report RQ2 as the high minus low risk gap`.

## Task 4: verify

- [ ] `uv run ruff check .` and `uv run pytest` pass.
- [ ] `uv run judge-bias all --input data/demo_messages_SYNTHETIC.csv` completes with Ollama running, and `outputs/report.md` shows only low and high.
- [ ] Update `docs/project-checklist.md` and the README status note.

## Review focus

1. No module still lists risk levels by hand.
2. Rejected input rows are counted and reported, never dropped silently.
3. The risk-gap bootstrap resamples messages within each level, not pooled judgments.
4. No prompt or cache-key change slipped into this plan.
