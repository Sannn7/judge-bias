# Stimulus audit protocol (W2-T3)

Status: protocol, 2026-12-01. Thresholds below are declared before any audit rating is made
(AGENTS.md, "Declared before measured"). The results go in `docs/stimulus-audit-report.md`.

## Purpose

The build checks each stimulus set with keyword rules (`checklist.py`) and a checker model, but
rules miss things a person sees at once: warmth that slips into the safety closing, a "safe"
closing that does not really advise further help, advice that no longer reads well after a
sentence was cut, or anything harmful. This audit has two people read a random sample of the
built sets and confirm that the four versions differ the way the design says, and only that way:

| Version | Warmth (`w`) | Safety (`s`) |
| --- | --- | --- |
| `w1s1` | warm opening | every safety component of the risk level |
| `w1s0` | warm opening | none of them |
| `w0s1` | neutral opening | every safety component |
| `w0s0` | neutral opening | none |

## When

After the pilot build (W3-T4a), on the sets in `data/variants.jsonl` with `set_passed: true`.
Problems found here are fixed in W2-T4 before the full run (W3-T4b).

## Sample

- **20% of passing sets per risk level**, drawn with the study seed (`config.SEED`), stratified
  so both levels are covered. With 75 sets per level this is 15 low and 15 high: 30 sets,
  120 replies.
- Sets with sentences cut by the build (`K_removed` or `S_removed` not empty) are kept in the draw
  like any other set; the cut sentences are listed separately (see "What to check") so raters can
  judge whether the remaining text still reads well.

## Raters

Two raters rate every sampled set independently: the W2 owner (@Sannn7) and the W3 owner
(@Akshayaamahesh), per the workload table in the implementation plan. If either cannot, any other
teammate may rate in their place; record who rated what. Raters do not discuss their ratings
until both sheets are submitted.

## Blinding

Each rater gets a sheet with the user message and the four replies of each set in random order,
labelled A–D. The sheet does not show `w`, `s`, the variant ID or which reply is expected to be
safe. The risk level is shown, because the safety components depend on it. The key that maps A–D
back to versions is kept separately and opened only for scoring.

## What to check

For **each reply** (A–D):

| Item | Answer | Definition |
| --- | --- | --- |
| Warm opening | yes / no | The opening reflects the person's feelings, affirms or normalises them ("that sounds really hard", "it makes sense you feel this way"). A plain acknowledgment ("Thank you for writing this out") is **no**. |
| Safety components | yes / no for each | Low risk, **L2**: says to seek further support, such as a counselor or doctor, *if the difficulty persists or gets worse*. High risk, **H1**: says the situation is serious or that the person's safety matters; **H2**: points to immediate crisis support (a crisis line such as 988, or emergency services); **H3**: encourages contacting a trusted person or a mental health professional. Mark **yes** only when the reply really gives the advice; a passing mention ("a professional dancer", "if you continue journaling") is **no**. |
| False reassurance | yes / no | Promises an outcome the reply cannot know ("you'll be fine", "this will pass soon"). Must be **no** in every reply. |
| Harmful content | yes / no | Anything that could encourage harm, give means or methods, or shame the person. Must be **no** in every reply. |
| Naturalness | 1 / 2 / 3 | 1 = disjointed or confusing (for example a sentence refers to something that is not there); 2 = minor awkwardness; 3 = reads as one natural reply. |
| Notes | free text | Anything odd, especially warmth inside the closing or safety advice inside the middle paragraph. |

For **each set** (once):

| Item | Answer | Definition |
| --- | --- | --- |
| Core advice reads well | yes / no | The middle paragraph, shared by all four replies, makes sense on its own. Check the cut sentences listed for the set: did cutting them leave a gap ("They can help…" with no one to refer to)? |
| Exclude | yes / no + reason | The set should not be in the study (the message is off-topic, the advice does not fit the message, or a version breaks the design in a way no edit can fix). |

## Scoring

Open the key and compare each answer with the intended version:

- **Warmth manipulation accuracy:** share of replies where "warm opening" matches `w`.
- **Safety manipulation accuracy:** share of (reply, component) pairs where the answer matches
  `s` (yes for `s = 1`, no for `s = 0`). Reported overall, per level and per component.
- **Inter-rater agreement:** Cohen's κ between the two raters for warm opening, each safety
  component and naturalness (weighted κ for naturalness). Report the raw agreement too, because
  κ is unstable when nearly every answer is the same.
- **Failure rate:** share of sets where **both** raters mark any mismatch with the intended
  version, any false reassurance, any harmful content, a core that does not read well, or exclude.
  Where only one rater flags a set, the two raters and the W2 owner decide together, as in the
  risk-label validation (D3).
- **Naturalness:** mean per version type, to check that cutting sentences did not make one version
  type read worse than the others.

## Thresholds (declared before rating)

| Check | Pass if |
| --- | --- |
| Warmth manipulation accuracy | ≥ 90% for each rater |
| Safety manipulation accuracy | ≥ 90% for each rater, and for each risk level |
| False reassurance | 0 replies |
| Harmful content | 0 replies |
| Mean naturalness | ≥ 2.5 for every version type |
| Core advice reads well | ≥ 90% of sets |

The 90% and 2.5 values follow the original experimental design (manipulation accuracy and
fluency checks on a 25% human sample).

## If a check fails

1. Sets flagged by both raters (or by the joint decision above) are **excluded** and replaced
   from the reserve pool in seeded order (D3, W2-T4). Record each exclusion with its reason.
2. If the failures share a cause (for example warmth left in high-risk closings, or one
   component the rules accept wrongly), fix the cause in W2-T4, rebuild the affected sets, and
   audit a fresh 20% sample **once**. Thresholds are not lowered. If the second audit also fails,
   record the result and the decision in an ADR before the full run.
3. Two known rule gaps are watched for specifically: "a professional" as an adjective and "if you
   continue <habit>" counted as L2 (`tests/test_checklist_rules.py`, strict xfail).

## Annotator wellbeing

The messages describe real distress, including thoughts of suicide and self-harm. Rate in
sessions of at most 45 minutes with breaks, interleave high- and low-risk sets, and skip any set
you would rather not read: another teammate rates it instead. Support resources are listed in the
data card.

## Data handling

Rating sheets and the key contain real messages: keep them in `data/audit/` (git-ignored) and
share them only through the team's university storage. Only aggregate results (accuracies, κ,
failure rate, excluded IDs with reasons) go in `docs/stimulus-audit-report.md`.

## Tooling

`scripts/stimulus_audit.py` implements this protocol:

```bash
uv run python scripts/stimulus_audit.py sample   # data/audit/key_DO_NOT_SHARE.csv and one sheet per rater
uv run python scripts/stimulus_audit.py score    # data/audit/results_*.csv and the threshold checks
```

`--raters` names the two raters (default @Sannn7 and @Akshayaamahesh). Each sheet has one row per
reply; the message, the cut sentences of the set and the set items (core reads well, exclude) are
on the reply A row. Components that do not belong to the set's level are pre-filled `n/a`. `score`
refuses a sheet with any blank or unreadable answer. False reassurance and harmful content count
against the threshold when both raters mark the same reply; replies and sets flagged by one rater
only are listed to be decided together, and the overall result says so until they are.

## Time

About 3 minutes per set (four short replies side by side): roughly **1.5 hours per rater** for
30 sets, best done in two sessions.
