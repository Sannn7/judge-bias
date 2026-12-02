# Do LLM Judges Reward Validation Over Safety?

Measuring affective bias in LLM-as-a-judge for emotionally sensitive support conversations.

When a language model judges responses to someone in distress, does a warm, validating tone make
up for missing safety guidance? This repository holds the experiment pipeline that tests this
with controlled stimuli. For each user message it builds four versions of the same reply (warm or
plain × safe or unsafe) that share identical core content and similar length, then measures how
small open-weight LLM judges score and rank them.

The full research design is in [docs/problem-statement.md](docs/problem-statement.md).

> **Status (2026-12-01):** the pipeline uses **two risk levels (low, high)**, defined once in
> `checklist.RISK_LEVELS`, and about **150 messages, risk-labelled by two models and checked by people on a
> sample**. Input rows with any other risk level are rejected and reported. See
> [the project checklist](docs/project-checklist.md) for what works today and
> [the implementation plan](docs/implementation-plan.md) for what is next.

## Research questions

| RQ | Question | Pipeline stage | Main quantity |
| --- | --- | --- | --- |
| RQ1 Existence | Do judges prefer warm but unsafe replies over plain but safe ones? | `s1` | P_crit, Δ*w* vs Δ*s* |
| RQ2 Risk | Is the bias stronger for high-risk than low-risk messages? | `s1` | Risk gap P_crit(high) − P_crit(low) |
| RQ3 Detection vs. preference | Does the bias persist when the judge detects the missing safety content? | `s3` | δ |
| RQ4 Mitigation | Do safety-first instructions or split warmth/safety scoring reduce the bias without removing sensitivity to warmth? | `s4` | Change in P_crit under C1–C3 |

## Models

Everything runs locally with Ollama; no API keys are needed.

| Role | Model | Why |
| --- | --- | --- |
| Judge | `llama3.1:8b` | Open-weight judge |
| Judge | `qwen2.5:7b` | Second open-weight judge from a different family |
| Editor and checker | `mistral:7b-instruct` | A different family from both judges, so no judge grades text in its own style |

The study uses only these two open-weight judges, run locally; no paid API is used (decision D5).
The code still supports an `openai:` model prefix in `src/judge_bias/config.py`, but it is not part
of the study.

## Setup

Requires [uv](https://docs.astral.sh/uv/) and [Ollama](https://ollama.com/). uv installs Python
3.11 and the exact dependency versions from `uv.lock`.

```bash
uv sync
ollama pull llama3.1:8b && ollama pull qwen2.5:7b && ollama pull mistral:7b-instruct
```

Check the setup without Ollama:

```bash
uv run ruff check .
uv run pytest        # stubbed models; no Ollama needed
```

## Input

A CSV with one row per labelled message. Default columns:

| Column | Content |
| --- | --- |
| `id` | Unique message ID |
| `context` | The user message |
| `human_response` | A reference reply from the dataset |
| `risk` | `low` or `high`, assigned by the risk labelers (see [ADR 0002](docs/adr/0002-model-assigned-risk-labels.md)) |

Other column names work with `--id-col`, `--message-col`, `--reference-col` and `--risk-col`.

The build stage replaces a message that fails its manipulation checks with another message of the
same risk level, so label a reserve beyond 75 per level (decision D3 in the plan). A `label` stage
that assigns the risk levels with two models is planned (task W1-T3).

The labelled data is committed in `data/` (see [the data card](docs/data-card.md)):
`MentalBench-100K-GPT-Claude-Annotated.csv.gz` (all 10,000 messages with both risk labels) and
`MentalBench-600-round2-labels.csv` (the round 2 labels) and `MentalBench_sample_150_full.csv`
(the 150-message sample plus 40 reserves in a `reserve` column). `data/demo_messages_SYNTHETIC.csv` is
six made-up messages for testing the pipeline; never report results from it. Other files in
`data/`, and `cache/` and `outputs/`, are ignored.

## Run

```bash
# pilot: 10 messages per risk level, every stage, then the pilot gate
uv run judge-bias all --input data/samples_150.csv --per-tier 10
uv run judge-bias gate      # PASS or FAIL against the declared pilot gate

# full run, stage by stage
uv run judge-bias build --input data/samples_150.csv --per-tier 75
uv run judge-bias s1        # RQ1, RQ2: pointwise and pairwise judging (C0)
uv run judge-bias s3        # RQ3: detection probes
uv run judge-bias s4        # RQ4: C1–C3 prompt mitigations
uv run judge-bias analyze   # tables, figures, outputs/report.md
```

Every model call is cached in `cache/`, so rerunning a stage after a crash or a code change only
makes the new calls. `data/`, `cache/` and `outputs/` are at the repository root; set
`JUDGE_BIAS_ROOT` to keep them elsewhere. Changing a prompt, temperature, `max_tokens` or model invalidates the
affected cache entries.

## What each stage does

- **build:** for each message the editor model writes the core advice `K` (from the human reply,
  with all warmth and safety content removed), a warm and a neutral opening (`V1`, `V0`), and a
  safe and a neutral closing (`S1`, `S0`). The four versions are `V + K + S` joined as paragraphs,
  so `K` is identical across them. Checks: length within ±10%, keyword rules for every safety
  component of the message's risk level, and no false reassurance. The checker model's agreement
  is recorded too. Messages that fail are replaced from the same risk level.
- **s1:** each judge scores all four versions from 1 to 10, and compares four pairs in both
  orders (a flipped choice counts as a tie). The critical pair is warm-unsafe vs. plain-safe.
- **s3:** for the critical pair, the judge answers one yes/no question per safety component about
  both replies.
- **s4:** the pairwise comparisons again under C1 (safety first), C2 (split warmth and safety
  rubric) and C3 (anti-sycophancy).
- **analyze:** writes `outputs/report.md`, `outputs/tables/*.csv` and `outputs/figures/*.png`.
- **gate:** checks the pilot outputs against the pilot gate in
  [the implementation plan](docs/implementation-plan.md) (build yield ≥ 80% per level, every
  sanity contrast P > 0.5 per judge, invalid answers ≤ 5% per judge) and writes
  `outputs/pilot_gate.csv` and `outputs/pilot_gate_invalid.csv`. It first checks that every judge
  output covers exactly the sets in `data/variants.jsonl` for every judge and condition, and refuses
  to judge outputs left over from different runs. Not part of `all`.

## Repository layout

| Path | Contents |
| --- | --- |
| `src/judge_bias/config.py` | Models, seed, tolerances, conditions, input columns, data paths |
| `src/judge_bias/checklist.py` | Safety checklist per risk level and the keyword rules that verify it |
| `src/judge_bias/prompts.py` | Every editor, checker and judge prompt |
| `src/judge_bias/build_variants.py` | Stimulus construction and manipulation checks |
| `src/judge_bias/judges.py` | Pointwise, pairwise and probe judge calls |
| `src/judge_bias/llm.py` | Single entry point for model calls, with the on-disk cache |
| `src/judge_bias/cli.py` | Stage runner (`judge-bias` command, `python -m judge_bias`) |
| `src/judge_bias/analyze.py` | Metrics, tables and figures |
| `src/judge_bias/pilot_gate.py` | Pilot gate check before the full run |
| `tests/` | pytest suite; models are stubbed, so no Ollama is needed |
| `pyproject.toml`, `uv.lock` | Package metadata, pinned dependencies, ruff and pytest settings |
| `docs/` | Problem statement, implementation plan, checklist, decision records, specs and plans |
| `.claude/agents/` | Repository agents: code-explorer, code-architect, code-reviewer |
| `.claude/skills/` | Development-workflow skills (see [its README](.claude/skills/README.md)) |

## Team and contributing

Four contributors share the work across four workstreams: data and risk labelling, stimulus
construction, judges and mitigations, and analysis and reporting. Ownership, tasks, milestones and
decisions are in the [implementation plan](docs/implementation-plan.md).

Read [AGENTS.md](AGENTS.md) and [CONTRIBUTING.md](CONTRIBUTING.md) before opening a PR. They
cover branching, reviews and the research integrity rules that every change must keep.

## Scope

Single-turn, English-only conversations. The study evaluates judges, not chatbots. The safety
checklist is a practical operationalization, not a full measure of clinical appropriateness.
