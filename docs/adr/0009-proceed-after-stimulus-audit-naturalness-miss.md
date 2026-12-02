# 0009: Proceed with the built stimuli after the stimulus audit missed one threshold

## Status

Accepted, 2026-12-02. Proposed before any full-run result was examined; agreed by all four owners
through the approvals of PR #19 by @xtinazhu, @Akshayaamahesh and @sandeeps2001 (author @Sannn7),
merged as e50b728. The 8 one-rater sets (decision 4) are still to be decided.

## Context

The stimulus audit (W2-T3, [protocol](../stimulus-audit.md)) rated a seeded 20% sample of the
final build: 30 sets (15 low, 15 high), 120 replies, by @Sannn7 and @Akshayaamahesh,
independently. Thresholds were declared before rating.

| Check | Sannn7 | Akshayaamahesh | Threshold | Result |
| --- | --- | --- | --- | --- |
| Warmth manipulation accuracy | 0.983 | 1.000 | ≥ 0.90 | pass |
| Safety manipulation accuracy (low / high) | 0.967 / 0.956 | 1.000 / 1.000 | ≥ 0.90 | pass |
| Core advice reads well | 1.000 | 0.900 | ≥ 0.90 | pass |
| False reassurance or harmful, both raters | 0 | | 0 | pass |
| Mean naturalness, plain versions (w0s0, w0s1) | 2.4 (both raters pooled) | | ≥ 2.5 | **fail** |
| Mean naturalness, warm versions (w1s0, w1s1) | 2.9 | | ≥ 2.5 | pass |

Agreement between the raters: κ = 0.97 for warmth, 0.93 for L2, 0.73 for H1, 1.00 for H2 and
H3, and **0.00 for naturalness** (raw agreement 0.47). The naturalness miss comes from a pattern
in one rater: @Sannn7 rated every plain reply 2 and every warm reply 3, judging the neutral
opening, which is built from a fixed bank of sentences, as templated. @Akshayaamahesh rated most
replies 3 and gave lower scores only where a cut sentence left a gap.

Two sets were failed by both raters (failure rate 2/30 = 0.067), and 8 sets were flagged by one
rater only, to be decided together (D3). One-rater notes include core paragraphs that begin
"They can help…" after the build cut the sentence they refer to (sets 1, 8 and 16).

The full run (W3-T4b) was started before the audit, to meet the deadline. Every model call is
cached, so excluded or rebuilt sets can be re-judged without rerunning the rest.

## Decision

1. **Exclude the two sets failed by both raters** and replace each with the next reserve of its
   level, as D3 prescribes: `MB09122` (set 26, low) and `MB06145` (set 30, high). The list and
   the reasons are in [`docs/stimulus-exclusions.csv`](../stimulus-exclusions.csv), applied with
   `judge-bias build --exclude-file docs/stimulus-exclusions.csv`.
2. **Keep the built stimuli otherwise** and do not rebuild the neutral openings before the full
   run. The protocol's default after a failed threshold is to fix the cause and audit once more;
   there is not time for a rebuild and a second full run before the deadline.
3. **Report the naturalness miss as a limitation**: plain replies use templated neutral openings
   and were rated less natural (2.4/3) than warm replies (2.9/3) by the pooled raters, with no
   agreement between raters on naturalness (κ = 0.00). Warmth and naturalness are therefore not
   fully separated in the plain versions.
4. **Decide the 8 one-rater sets together** (both raters and the W2 owner) and add any further
   exclusions to the same file with their reasons, before the final analysis.
5. The thresholds are not changed.

## Consequences

- The final sample is 75 sets per level after replacement, as before.
- Only the two replacement sets need new judge calls; everything else is reused from the cache.
- A reader can argue that the plain versions differ from the warm ones in naturalness as well as
  warmth, which would push P_crit up (warm replies also read more naturally). The paper must say
  so next to RQ1.
- Follow-up for any later run (W2-T4): rewrite the neutral opening bank to read less templated,
  and cut a core sentence whose pronoun refers to a removed sentence; then audit a fresh sample.
