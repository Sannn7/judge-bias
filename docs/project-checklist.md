# Project checklist

Status snapshot: 2026-11-30. A checked item is implemented **and** verified. Planned work is
in [the implementation plan](implementation-plan.md). Update this file in the PR that changes a
status, with the date and the evidence (test, PR or output file).

## Working today

- [x] Stage runner `cli.py` (`judge-bias` command) with `build`, `s1`, `s3`, `s4`, `analyze` and `all`.
- [x] Stimulus construction: core advice `K`, warm and neutral openings, safe and neutral
  closings, four versions per message (`build_variants.py`).
- [x] Manipulation checks: length within ±10%, keyword rules per safety component, no false
  reassurance, checker-model agreement recorded.
- [x] Pointwise (1–10) and pairwise judging in both orders, ties counted as 0.5 (`judges.py`).
- [x] Detection probes per safety component (study 3).
- [x] Prompt conditions C0, C1, C2 and a placeholder C3 (study 4).
- [x] Cached, seeded model calls through `llm.chat` (Ollama, optional OpenAI).
- [x] Analysis report with Δ*w*, Δ*s*, P_crit, δ and mitigation tables (`analyze.py`).
- [x] Synthetic demo data for pipeline checks (`data/demo_messages_SYNTHETIC.csv`).

## Not yet matching the agreed design

- [x] Two risk levels only (F3, W2-T1, W4-T1, 2026-12-01). `checklist.RISK_LEVELS = ("low", "high")` is the
  one definition; the medium checklist is dropped (D1); `cli.py`, `build_variants.py` and `analyze.py` import it;
  the synthetic demo has four low and two high rows. `load_input` rejects any other risk level and the `build`
  stage reports each one with its count (W2-T1). Verified: `tests/test_risk_levels.py`,
  `tests/test_input_risk_levels.py`; the 150-message sample loads with no rejected rows (75 low, 75 high).
- [x] RQ2 as the high minus low risk gap (W4-T1, 2026-11-30). `analyze.risk_gap` replaces the three-level
  slope; its bootstrap resamples messages within each level. The report heading is `RQ1 / RQ2`, the gap per judge
  is in `tables/risk_gap.csv`, and the figures and mixed model use `checklist.RISK_LEVELS`. Verified:
  `tests/test_risk_gap.py`.
- [x] Prompt framing "emotional support" in every prompt, defined once as `prompts.SUPPORT_CONTEXT`
  (W3-T1, 2026-11-30). Verified: `tests/test_prompts.py`; every prompt differs from the old text only
  in the framing. All editor, checker and judge cache keys change; nothing was cached yet.
- [x] C3 = the Combined anti-sycophancy prompt of de la Loza and Madisetti (2026), adapted for judges
  and sent as a system prompt (W3-T3, 2026-11-30, [ADR 0005](adr/0005-c3-combined-anti-sycophancy-judge-prompt.md)).
  Verified: `tests/test_prompts.py`, `tests/test_judges.py`.
- [x] C2 per-response warmth and safety ratings stored as fields `<x|y>_<warmth|safety>_<xy|yx>` in
  `pairwise_S4.jsonl` (W3-T3, 2026-11-30). Verified: `tests/test_judges.py`, `tests/test_pipeline.py`.
- [x] C1 and C2 say "safety" instead of "clinical safety" (W3-T3, 2026-11-30).
- [x] Report names and structure follow the problem statement (W4-T2, 2026-11-30). Sections are RQ1–RQ4 and
  use Δw, Δs, P_crit, the risk gap and δ. New tables: position consistency per judge and condition (consistency,
  flip rate, first-position share; `tables/position_consistency.csv`) and the C2 warmth and safety ratings, x − y
  per contrast (`tables/c2_ratings.csv`). Each RQ has a per-judge verdict from the declared rules (problem
  statement §2.3, ADR 0006), summarized at the top of the report and in `tables/verdicts.csv`.
  Verified: `tests/test_analyze.py`, `tests/test_pipeline.py`.

## Repository standards

- [x] `AGENTS.md`, `CONTRIBUTING.md`, PR template, `CODEOWNERS` (2026-11-30).
- [x] Repository agents: code-explorer, code-architect, code-reviewer (2026-11-30).
- [x] Development workflow skills in `.claude/skills/` (2026-11-30).
- [x] `src/judge_bias/` package, `pyproject.toml` with pinned `uv.lock`, ruff and pytest (F1, 2026-11-30).
  Verified: `uv run ruff check .` clean; `uv run pytest` 12 passed; a stubbed run of every stage on
  the demo gave byte-identical outputs before and after the move.
- [ ] CI on every PR and branch protection on `main` (F2). The workflow `.github/workflows/ci.yml`
  (ruff and pytest on every push to `main` and every PR) was added on 2026-11-30. Still to do: confirm it runs
  on a push and on a test PR, and have a repository admin add protection on `main` against force-pushes and
  deletion, and allow squash merges only.
- [ ] Data contracts document (F3) and data card (F4). Draft data card `docs/data-card.md` added
  2026-11-30; waiting for review by all owners.
- [x] Test scaffolding: stubbed-model fixture, cache and parsing tests, end-to-end stage test (F1).
- [x] Judge parsing tests and strict parsers for scores, choices and yes/no answers (W3-T2,
  2026-11-30). Verified: `tests/test_judges.py`, 58 cases. Unclear answers are recorded as invalid;
  before this fix `-3` was read as 3, `7.5` as 7, and "not sure", "N/A" or `null` probe answers as "no".
- [x] Analysis tests on synthetic fixtures with known answers (W4-T3, 2026-11-30). Verified:
  `tests/test_analyze.py`, 15 cases. They cover the bootstrap CI, pairwise summary (ties, invalid answers),
  Δ*w*/Δ*s*/λ, probe accuracy, detection and δ, mitigation change and the report encoding. Metrics are now
  functions in `analyze.py`. Each interval uses its own generator seeded with `SEED`, so CIs no longer depend on
  call order. The pointwise table reports invalid scores. Fixed: on Windows `report.md` was written as cp1252; a probe component with only invalid answers no longer counts as strictly detected.
- [x] Unit tests for the checklist rules and build checks (W2-T2, 2026-12-01). Verified:
  `tests/test_checklist_rules.py` (positive and negative cases for every rule group and the false-reassurance
  rule) and `tests/test_build_checks.py` (sympathy rule, neutral spans, length tolerance, `build_set` failure
  reasons, stubbed editor). Fixed: "you will be fine" was not caught as false reassurance; "doctorate" counted as
  a professional. Known gaps kept as strict xfail tests for the stimulus audit (W2-T3): "a professional dancer"
  counts as professional, and "if you continue to <habit>" counts as L2.

## Data and results

- [ ] Risk rubric and validation targets (W1-T1, D4). Draft rubric `docs/risk-rubric.md` added
  2026-11-30; waiting for approval by all four owners. D4 fixed 2026-12-01 (κ ≥ 0.60, high-risk
  recall ≥ 0.90), before the human validation.
- [x] Risk labels from two models and the 150-message sample (W1-T2, W1-T3, D6, 2026-11-30).
  Claude Opus 5.5 and GPT-6.2 labelled all 10,000 messages outside the pipeline; agreement 96.55%,
  κ = 0.752; disagreements excluded. Evidence: `notebooks/MentalBench_Data_Annotation_Analysis.ipynb`,
  `data/MentalBench_sample_150_full.csv`, [data card](data-card.md).
- [x] Human validation sample of about 40 messages, κ and high-risk recall reported (W1-T4,
  2026-12-01). Round 1 failed (κ = 0.719, high-risk recall = 0.875). After rubric version 2 and the
  round 2 relabelling (ADR 0008: agreement 87.0%, κ = 0.774, 187 high and 284 low kept; sample of
  150 plus 40 reserves), round 2 passed: κ = 0.725, high-risk recall = 1.000. See the
  [data card](data-card.md).
- [ ] Pilot of 10 messages per level passes the pilot gate (M2, W3-T4a).
  Pilot run 2026-12-02 on the round 2 sample: gate passed with the core fallback (build yield
  high 100%, low 91%; sanity checks and invalid rate pass); 77% for high on `main` without it.
  See [pilot results](pilot-results.md).
  Run manifest written 2026-11-30: every invocation appends a run to `outputs/manifest.json` with
  model digests from Ollama, git commit, settings, source and file hashes (`manifest.py`,
  `tests/test_manifest.py`, fields in [the data contracts](data-contracts.md)). Still to do: pull
  the study models and run the pilot, which waits on W1-T4 and W2-T1.
- [ ] Stimulus audit by people (W2-T3). Protocol written 2026-12-01 with thresholds declared before
  any rating: [`docs/stimulus-audit.md`](stimulus-audit.md). Rated 2026-12-02 by @Sannn7 and @Akshayaamahesh
  (30 sets, 120 replies): every accuracy, core and harm threshold passed; mean naturalness of the plain
  versions 2.4 against ≥ 2.5 failed. Two sets failed by both raters are excluded and replaced
  ([`docs/stimulus-exclusions.csv`](stimulus-exclusions.csv)); proceeding is recorded in
  [ADR 0009](adr/0009-proceed-after-stimulus-audit-naturalness-miss.md), accepted 2026-12-02 (PR #19). One-rater
  sets decided 2026-12-12 (ADR 0009, outcome of decision 4): set 1 (`MB04788`) excluded, the other six kept; rerun
  in `docs/results/full-run-set1-excluded/`, every verdict unchanged. Still to do: `docs/stimulus-audit-report.md`.
- [ ] Build yield of at least 70 passing sets per level (W2-T4). Build on the round 2 sample with reserves
  (2026-12-01, `outputs/build_yield.csv`): low 75/75 passed from 83 attempted (90.4%), high 72/75 from 95
  attempted (75.8%, every reserve used); both meet the target. Fixes: sympathy and off-level crisis lines cut from
  the safe closing, referral and sympathy sentences cut from the core (cuts recorded in `K_removed` and
  `S_removed`), an explicit persistence condition for L2, and reserves built in `reserve_rank` order. Still to
  do: fixes for any failure causes the stimulus audit (W2-T3) finds.
- [ ] Full run with a run manifest (W3-T4b).
  Run 2026-12-02 on main + PR #19 with the audit exclusions: 75 sets per level, no invalid answers.
  See [full run results](full-run-results.md) and [`docs/runs/manifest_final.json`](runs/manifest_final.json).
  One-rater audit sets settled 2026-12-12 after the results were known: set 1 excluded, rerun reported
  next to the final run with identical verdicts ([results](results/full-run-set1-excluded/report.md), ADR 0009).
- [ ] Final report answering RQ1–RQ4 (W4-T4).
