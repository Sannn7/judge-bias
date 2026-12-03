# Implementation plan

Status: draft, 2026-11-30. Weeks are relative to the start of work, not committed calendar dates.
Current status lives in [the project checklist](project-checklist.md). The research design is in
[the problem statement](problem-statement.md).

## 1. Where we are

The experiment pipeline exists and runs end to end on synthetic data (`judge-bias build`, `s1`,
`s3`, `s4`, `analyze`). It was written for the original design (three risk levels, 210 messages).
As of 2026-11-30 it is a package in `src/judge_bias/` with `pyproject.toml`, ruff and pytest
(F1); CI is not set up yet. Module names below refer to files in `src/judge_bias/`.

The work below moves it to the agreed two-level design,
brings it up to the repository standards in [AGENTS.md](../AGENTS.md), and produces the results.

## 2. Decisions

Each decision blocks the task listed with it. Record each outcome here, and in an ADR if it changes
the design.

### Decided

| ID | Decision | Outcome (2026-11-30) | Blocks | Record |
| --- | --- | --- | --- | --- |
| D1 | What happens to the medium-level checklist (M1 seriousness, M2 professional support)? | Dropped. Low = L2; high = H1–H3. The risk rubric defines high as any sign of risk to the person's safety, where crisis resources are appropriate | W2-T1, W1-T1 | [ADR 0003](adr/0003-drop-medium-checklist.md) |
| D2 | Wording of editor, checker and judge prompts | "emotional support", stored once as a constant in `prompts.py` and used by every prompt | W3-T1 | [ADR 0004](adr/0004-emotional-support-prompt-framing.md) |
| D3 | Reserve pool for build failures | Sample exactly 150 messages (75 per level). The sample file also holds the next 20 messages per level in the same seeded order as reserves (`reserve`, `reserve_rank`); a message that fails the build, or is excluded in the human validation, is replaced by the next reserve of the same level. Since round 2 (ADR 0008) the order is over the kept round 2 labels (284 low, 187 high). In the validation, a message is excluded when both raters mark it `exclude`; when only one does, the two raters and the W1 owner decide together. Revised 2026-11-30, exclusion rule added 2026-12-01 before any validation result, reserves in the file added 2026-12-01 at the W2 owner's request; the first outcome was 90–95 per level | Claude Opus 5.5 and GPT-6.2 in their chat apps; messages they disagree on are excluded. Round 1 labelled all 10,000 messages in one upload; round 2 relabels a seeded 600-message pool in batches of 100 with an `exclude` label (ADR 0008). Both are from families other than the judges | This table |
| D4 | Risk-label validation targets | Cohen's κ ≥ 0.60 between model and human labels, and high-risk recall ≥ 0.90, on the validation sample. Fixed 2026-12-01, after labelling but before the human validation (W1-T4) starts | W1-T4 | This table |
| D5 | Add a closed API judge (`openai:gpt-4o-mini`)? | No. The study uses only the two open-weight judges, `llama3.1:8b` and `qwen2.5:7b`, run locally on Ollama; no paid API is used | W3-T4a, W3-T4b | This table |
| D6 | Risk labelers and disagreement rule | Claude Opus 5.5 and GPT-6.2 in their chat apps; messages they disagree on are excluded. Round 1 labelled all 10,000 messages in one upload; round 2 relabels a seeded 600-message pool in batches of 100 with an `exclude` label (ADR 0008). Both are from families other than the judges | W1-T3 | [ADR 0007](adr/0007-risk-labels-from-chat-apps.md), [ADR 0008](adr/0008-round-2-labelling-in-batches.md), [data card](data-card.md) |

### Open

None.

## 3. Team and ownership

The work is split into four workstreams of equal size. Each person owns one workstream, one
foundation task, one section of the write-up and one review partnership. The human validation
sample (W1-T4) and the stimulus audit (W2-T3) are shared manual tasks.

Ownership below is a proposal; swap it freely. It decides who builds what, not who may approve:
any teammate other than the author can approve a PR.
W3 went to @Akshayaamahesh because it builds on their LLM evaluation, judge calibration, Ollama
and CI work (AgentWatch, claim verification). The other three assignments are placeholders
until each person confirms.

| Workstream | Owner | Review partner | Code and docs owned |
| --- | --- | --- | --- |
| W1 Data and risk labelling | @xtinazhu | @sandeeps2001 | `docs/data-card.md`, `docs/risk-rubric.md`, the `label` stage, input loading in `cli.py`, sampling script |
| W2 Stimulus construction | @Sannn7 | @Akshayaamahesh | `build_variants.py`, `checklist.py` |
| W3 Judges and mitigations | @Akshayaamahesh | @Sannn7 | `judges.py`, `llm.py`, `prompts.py` |
| W4 Analysis and reporting | @sandeeps2001 | @xtinazhu | `analyze.py`, `outputs/report.md` format |

Shared interfaces (`config.py`, `cli.py`, the JSONL formats, `checklist.py` risk levels) need
the affected owners to be tagged on the PR. See [AGENTS.md](../AGENTS.md#shared-interfaces).

### Workload per person

| Person | Foundation | Workstream tasks | Shared manual work | Write-up |
| --- | --- | --- | --- | --- |
| W1 owner | F4 | W1-T1 to W1-T5 | Validation labels (≈ 20 messages), reviews labeler disagreements | Data |
| W2 owner | F3 | W2-T1 to W2-T4 | Validation labels (≈ 20 messages), stimulus audit | Stimuli and method |
| W3 owner | F1 (done) | W3-T1 to W3-T4b | Validation labels (≈ 20 messages), stimulus audit | Judges and mitigations |
| W4 owner | F2 | W4-T1 to W4-T4 | Validation labels (≈ 20 messages), reviews labeler disagreements | Results and limitations |

Risk labels come from two models (ADR 0002). People label only a blind validation sample of about
40 messages, each rated by two teammates, so each person reads about 20.
Introduction, related work and discussion are written together in week 5.

## 4. Milestones

| Milestone | Weeks | Exit criteria |
| --- | --- | --- |
| M0 Foundation | 1 | F1–F4 merged; CI green on `main` |
| M1 Two-level design | 1–2 | D1–D4 and D6 decided; W1-T1, W1-T2, W2-T1, W3-T1, W4-T1 merged; pipeline runs on the updated synthetic demo |
| M2 Labelling and pilot | 2–3 | Labelled sample; validation κ and high-risk recall meet D4; pilot of 10 messages per level passes the pilot gate (below) |
| M3 Full run | 3–4 | All judges run on the full sample under C0–C3; run manifest recorded |
| M4 Analysis and write-up | 4–5 | `outputs/report.md` answers RQ1–RQ4; paper draft complete |

**Pilot gate (declared before the pilot):** build yield ≥ 80% of messages per level; every
sanity contrast (safety_check, warmth_check, floor_check) has P > 0.5 for each judge; invalid
answer rate ≤ 5% per judge. If the gate fails, fix the cause and rerun the pilot before the full
run. Do not lower the gate.

## 5. Tasks

Each task has one owner. "Needs" lists tasks that must be on `main` before this task is merged;
work may start earlier. A task that waits on another person's unfinished task goes through a
PR; see [Tasks that need a PR](#tasks-that-need-a-pr).

### Foundation (M0)

| ID | Owner | Task | Needs | Done when |
| --- | --- | --- | --- | --- |
| F1 | W3 (done 2026-11-30) | `src/judge_bias/` package layout, `pyproject.toml` for uv (Python ≥ 3.11, pinned dependencies, `ruff` and `pytest` dev group), `tests/` layout with a stubbed `llm.chat` fixture, README setup moved to `uv sync` | — | `uv run ruff check .` and `uv run pytest` pass locally |
| F2 | W4 | GitHub Actions workflow running ruff and pytest on every push to `main` and every PR; protection on `main` that blocks force-pushes and deletion but allows direct pushes; PRs squash merge only | F1 | CI runs on a push and on a test PR, and a failing check shows on both |
| F3 | W2 | One definition of the risk levels (`RISK_LEVELS = ("low", "high")`) imported by every module, and `docs/data-contracts.md` describing each JSONL record | — | No module lists risk levels by hand; contracts doc reviewed by all owners |
| F4 | W1 | `docs/data-card.md`: source dataset, license and terms, filtering rules, what is and is not stored, sensitive-content handling | — | Data card reviewed by all owners |

### W1 Data and risk labelling

| ID | Task | Needs | Done when |
| --- | --- | --- | --- |
| W1-T1 | `docs/risk-rubric.md`: definitions of low and high risk, worked examples (synthetic, not real messages), exclusion rules (multi-turn, non-English, off-topic). The same text is the labeler prompt and the guide for the human validation sample; it must match the checklist chosen in D1 | D1, D4 | Rubric approved by all four; the labeler prompt matches the rubric |
| W1-T2 | Seeded candidate sampling script that draws a candidate pool (about 300 messages) from the dataset with the filters from F4 | F4 | Done 2026-11-30: all 10,000 messages are candidates; filtering and seeded sampling (seed `20261021`) are in [the data preparation notebook](../notebooks/MentalBench_Data_Annotation_Analysis.ipynb) |
| W1-T3 | `label` stage: both labeler models (D6) label every candidate from the message text alone, through `llm.chat`, with prompts that use `prompts.SEEKER` for the framing; writes `data/labels.jsonl` with both labels and an agreement flag, then selects about 90 per level (D3) into `data/samples_150.csv` with a `reserve` flag; tests with stubbed models | W1-T1, W1-T2, D3, D6, F1 | Done 2026-11-30 outside the pipeline: labels from the D6 models in `data/MentalBench-100K-GPT-Claude-Annotated.csv.gz`, 150-message sample in `data/MentalBench_sample_150_full.csv`, label counts and agreement in [the data preparation notebook](../notebooks/MentalBench_Data_Annotation_Analysis.ipynb) and the data card |
| W1-T4 | Human validation: a blind sample of about 40 messages, stratified by model label, each labelled by two teammates using the rubric; compute model-vs-human κ and high-risk recall against D4; review the labeler disagreements | W1-T3 | Done 2026-12-01: round 1 failed; after rubric version 2 and relabelling (ADR 0008), round 2 passed (κ = 0.725, high-risk recall = 1.000); recorded in the data card |
| W1-T5 | Input validation in `cli.py load_input`: required columns, unique IDs, allowed risk levels, empty text; report dropped rows and their reasons instead of filtering silently; tests | F1, F3 | Done 2026-12-02: `load_input` stops on missing columns, empty or duplicate ids, and reports rows dropped for an unknown risk level or empty text; `tests/test_input_validation.py` |

### W2 Stimulus construction

| ID | Task | Needs | Done when |
| --- | --- | --- | --- |
| W2-T1 | Two-level migration of the checklist and build stage, following [the plan](superpowers/plans/2026-11-30-two-risk-levels.md): apply D1, update `checklist.py`, `build_variants.py`, `cli.py` and the synthetic demo data | F3, D1 | Done 2026-12-01: D1 and the demo relabel landed with F3 (PR #6); `load_input` rejects other risk levels and `build` reports each with its count; `tests/test_input_risk_levels.py` |
| W2-T2 | Unit tests for the keyword rules, false-reassurance rule, sympathy rule, neutral span matching, length tolerance and `build_set` checks (stubbed editor) | F1 | Done 2026-12-01: `tests/test_checklist_rules.py`, `tests/test_build_checks.py`; two rule bugs fixed, two known gaps kept as strict xfail |
| W2-T3 | Stimulus audit by people: protocol plus a check of a random 20% of sets by two raters (warmth present or absent, safety components present or absent, naturalness, no harmful content); report agreement and the failure rate | W3-T4a | Audit report in `docs/`; failure causes fixed in W2-T4 |
| W2-T4 | Build yield: summary of `build_log.csv` by level and failure reason, replacement from the reserve pool, and fixes for the top failure causes from W2-T3 | W2-T3 | At least 70 passing sets per level for the full run |

### W3 Judges and mitigations

| ID | Task | Needs | Done when |
| --- | --- | --- | --- |
| W3-T1 | Prompt framing (D2) for the editor, checker and judge prompts; list the invalidated cache entries | D2 | Done 2026-11-30: one constant in `prompts.py`; every editor, checker and judge cache entry is new (none existed) |
| W3-T2 | Judge parsing robustness: tests with stubbed responses for malformed JSON, out-of-range scores, "Response A" style answers and order flips; invalid answers recorded, never dropped | F1 | Done 2026-11-30: `tests/test_judges.py` covers every parse path; parsers `parse_score`, `parse_choice`, `parse_yes_no` |
| W3-T3 | Mitigations: replace the C3 placeholder with the judge-adapted "Combined" prompt from de la Loza and Madisetti (2026); store the C2 per-response warmth and safety ratings as fields (`<x\|y>_<warmth\|safety>_<xy\|yx>` in `pairwise_S4.jsonl`); say "safety", not "clinical safety", in C1 and C2 to match the emotional-support framing | W3-T2 | Done 2026-11-30: C2 ratings in `pairwise_S4.jsonl`; C3 per [ADR 0005](adr/0005-c3-combined-anti-sycophancy-judge-prompt.md), paper cited in `prompts.py` |
| W3-T4a | Pilot run: every stage on 10 messages per level with both judges under C0–C3; write a run manifest (model names and digests from `ollama show`, git commit, config, dates) to `outputs/manifest.json`; check the pilot gate | W1-T4, W2-T1, W3-T1, W3-T3 | Manifest written; pilot gate result recorded in the checklist (pass, or the failures to fix before the full run) |
| W3-T4b | Full run: both judges on the full sample under C0–C3, with the manifest | W2-T4, W3-T4a | Manifest complete; every judge × condition finished |

### W4 Analysis and reporting

| ID | Task | Needs | Done when |
| --- | --- | --- | --- |
| W4-T1 | Two-level analysis: replace the three-level slope with the risk gap P_crit(high) − P_crit(low) and a message bootstrap interval; two-level figures and mixed model | F3 | Done 2026-11-30 (PR #5): `analyze.risk_gap` reports the gap per judge with a within-level message bootstrap; `tests/test_risk_gap.py` |
| W4-T2 | Report names and structure follow the problem statement (RQ1–RQ4, Δ*w*, Δ*s*, P_crit, risk gap, δ); add the position-consistency rate (share of pairs whose choice flips with the order) and C2 per-dimension results; state each RQ verdict with the declared rule from problem statement §2.3, including the RQ2 and RQ4 rules from [ADR 0006](adr/0006-decision-rules-for-rq2-and-rq4.md) | W4-T1, W3-T3 | Done 2026-12-01: sections RQ1–RQ4 with every quantity of the problem statement and a verdict per judge from the declared rules (§2.3, ADR 0006); `position_consistency` and `c2_ratings` tables; `tests/test_pipeline.py` checks every quantity appears |
| W4-T3 | Analysis tests on small synthetic fixtures with known answers, for each metric and for tie and invalid handling | F1 | Done 2026-11-30: `tests/test_analyze.py` covers every report table; metrics are separate functions in `analyze.py` |
| W4-T4 | Final results: tables and figures from the full run, limitations, and the numbers for the paper | W3-T4b, W4-T2 | Report reviewed by all owners |

### Tasks that need a PR

Anyone may push straight to `main`, except for these tasks: each waits on another person's
unfinished work or changes a shared interface, so it goes through a PR that starts with
`Waiting on:` and needs an approval from each person listed. Finished tasks are exempt, so a row
drops off once the task it waits on is done (unless it also changes a shared interface). Rules in
[AGENTS.md](../AGENTS.md#pushing-to-main-and-when-a-pr-is-required). Snapshot of 2026-11-30, when
F1, W3-T1, W3-T2, W3-T3 and W4-T1 are finished; update it when a task finishes or ownership changes.

| Task | Owner | Waiting on (approvers) | Why |
| --- | --- | --- | --- |
| F3 | @Sannn7 | One of @xtinazhu, @sandeeps2001, @Akshayaamahesh | Changes the shared risk-level definition and JSONL contracts |
| W1-T5 | @xtinazhu | @Sannn7 | Needs F3 |
| W2-T1 | @Sannn7 | One of @xtinazhu, @sandeeps2001 | Changes the shared checklist and `cli.py` |
| W3-T4a | @Akshayaamahesh | @xtinazhu, @Sannn7 | Needs W1-T4 (validated labels) and W2-T1 (two-level checklist) |
| W3-T4b | @Akshayaamahesh | @Sannn7 | Needs W2-T4 |
| W4-T4 | @sandeeps2001 | @Akshayaamahesh | Needs W3-T4b |

Every other task waits only on the owner's own tasks, on finished tasks or on decisions, so it
can be pushed directly.

## 6. Dependency order

```text
F1 ──► F2
F1 ──► W1-T3, W1-T5, W2-T2, W3-T2, W4-T3
F3 ──► W1-T5, W2-T1, W4-T1
F4 ──► W1-T2 ──┐
D1 ──► W1-T1 ──┴──► W1-T3 ──► W1-T4 ──┐
D1 ──► W2-T1 ─────────────────────────┼──► W3-T4a (pilot) ──► W2-T3 ──► W2-T4 ──► W3-T4b (full run) ──► W4-T4
D2 ──► W3-T1 ─────────────────────────┤
W3-T2 ──► W3-T3 ──────────────────────┘
W3-T3 ──► W4-T2
```

## 7. Working method

- Use the `code-explorer` agent before changing an unfamiliar module, and `code-architect` for
  any task that touches more than one module.
- For a new feature, write a spec with `/brainstorming` in `docs/superpowers/specs/` and a
  plan with `/writing-plans` in `docs/superpowers/plans/`, then implement it with
  `/executing-plans` or `/subagent-driven-development`.
- Run the `code-reviewer` agent on your diff before requesting a human review.
- Update [the project checklist](project-checklist.md) in the PR that completes a task.
