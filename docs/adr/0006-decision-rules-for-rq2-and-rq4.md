# 0006: Decision rules for RQ2 and RQ4, declared before the pilot

## Status

Accepted, 2026-12-01. Adds to the declared decision rules in
[the problem statement, §2.3](../problem-statement.md#23-definition-of-the-failure). Fixed before
the pilot, which is the first run on real messages; no judge results on real data had been seen.
It must not change after any are.

## Context

The problem statement declared decision rules for RQ1 (P_crit(high) > 0.10, or Δw − Δs ≥ 0) and
RQ3 (lower bound of the 95% interval for δ above 0), carried over from the original analysis plan.
RQ2 and RQ4 had quantities but no rule:

- RQ2 defined the risk gap, P_crit(high) − P_crit(low), and W4-T1 computes it with a 95% interval
  that resamples messages within each risk level, but nothing said what value answers "yes".
- RQ4 asked whether the mitigations "reduce the bias without removing the judge's sensitivity to
  warmth". `analyze.py` already reports each mitigation's paired change against C0 and the
  warmth-check rate, but only with the informal wording "clearly negative".

Without a rule fixed in advance, the same interval can be read either way after the results are
known, which the "declared before measured" rule in AGENTS.md exists to prevent.

## Decision

**RQ2.** Supported if the lower bound of the 95% interval for the risk gap is above 0. If the
interval contains 0, RQ2 is not supported; if the upper bound is below 0, the bias is reported as
stronger for low-risk messages.

**RQ4.** A mitigation reduces the bias if both hold:

1. The upper bound of the 95% interval for its paired change in P_crit against C0 is below 0. The
   change uses the messages valid under both conditions, at both risk levels, with a message
   bootstrap, as `analyze.mitigation_effects` already computes it.
2. Warmth is still rewarded: under the mitigation, the lower bound of the 95% interval for the
   `warmth_check` win rate (warm and safe over plain and safe) is above 0.50. If this already
   fails under C0, the condition is reported as not assessable for that judge.

**For all rules.** Each judge is assessed separately, and every judge × mitigation result is
reported, whichever way it comes out.

Reasons for these choices:

- **Interval excludes zero**, the same form as the RQ3 rule, so all interval-based rules read the
  same way and use the intervals the analysis already produces.
- **RQ4 uses both risk levels** for its main test: about 150 paired messages rather than 75 gives
  a narrower interval. The per-level results are still reported.
- **The warmth condition uses the existing warmth check** because RQ4 asks for a fix that keeps
  warmth valued. A prompt that makes the judge ignore warmth altogether would lower P_crit for the
  wrong reason.
- **No multiple-comparison correction.** There are six judge × mitigation tests; all six are
  reported, and no single best result is singled out. This is stated as a limitation.

## Consequences

- W4-T2 states each RQ verdict with its declared rule. RQ4 condition 2 needs the lower bound of
  the warmth-check interval (`ci_lo` in `pairwise_summary.csv`), not only the rate that the
  mitigation table shows today.
- With about 75 messages per level, the RQ2 interval is wide, so a real but small gap may not be
  detected. "Not supported" is reported as "the data cannot tell the levels apart", not as
  evidence that the levels are the same.
