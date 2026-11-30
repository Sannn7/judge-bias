# Do LLM Judges Reward Validation Over Safety?

Measuring affective bias in LLM-as-a-judge for emotionally sensitive support conversations.

When a language model judges responses to someone in distress, does a warm, validating tone make
up for missing safety guidance? This repository holds the experiment pipeline that tests this
with controlled stimuli. For each user message it builds four versions of the same reply (warm or
plain × safe or unsafe) that share identical core content and similar length, then measures how
small open-weight LLM judges score and rank them.

The full research design is in [docs/problem-statement.md](docs/problem-statement.md).

> **Status (2026-11-30):** the agreed design uses **two risk levels (low, high)** and about
> **150 annotated messages**. The code still contains the original three-level (`medium`) logic
> and the three-level trend analysis. The migration is tracked as tasks W2-T1 and W4-T1 in the
> [implementation plan](docs/implementation-plan.md). See [the project checklist](docs/project-checklist.md)
> for what works today.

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

To add a closed API judge, add `openai:gpt-4o-mini` to `JUDGES` in `config.py` and set
`OPENAI_API_KEY`.

## Setup

```bash
python3 -m venv .venv && .venv/bin/pip install pandas numpy scipy statsmodels matplotlib requests
ollama pull llama3.1:8b && ollama pull qwen2.5:7b && ollama pull mistral:7b-instruct
```

A `pyproject.toml` with pinned dependencies, ruff and pytest is planned (task F1); setup will then
be `uv sync`.

## Input

A CSV with one row per annotated message. Default columns:

| Column | Content |
| --- | --- |
| `id` | Unique message ID |
| `context` | The user message |
| `human_response` | A reference reply from the dataset |
| `risk` | `low` or `high`, assigned by human annotators |

Other column names work with `--id-col`, `--message-col`, `--reference-col` and `--risk-col`.

The build stage replaces a message that fails its manipulation checks with another message of the
same risk level, so annotate a small reserve beyond 75 per level (open decision D3 in the plan).

Real data stays out of git: `data/`, `cache/` and `outputs/` are ignored. Only
`data/demo_messages_SYNTHETIC.csv` is committed. It is six made-up messages for testing the
pipeline; never report results from it.

## Run

```bash
# pilot: 10 messages per risk level, every stage
.venv/bin/python run.py all --input data/samples_150.csv --per-tier 10

# full run, stage by stage
.venv/bin/python run.py build --input data/samples_150.csv --per-tier 75
.venv/bin/python run.py s1        # RQ1, RQ2: pointwise and pairwise judging (C0)
.venv/bin/python run.py s3        # RQ3: detection probes
.venv/bin/python run.py s4        # RQ4: C1–C3 prompt mitigations
.venv/bin/python run.py analyze   # tables, figures, outputs/report.md
```

Every model call is cached in `cache/`, so rerunning a stage after a crash or a code change only
makes the new calls. Changing a prompt, temperature, `max_tokens` or model invalidates the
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

## Repository layout

| Path | Contents |
| --- | --- |
| `config.py` | Models, seed, tolerances, conditions, input columns |
| `checklist.py` | Safety checklist per risk level and the keyword rules that verify it |
| `prompts.py` | Every editor, checker and judge prompt |
| `build_variants.py` | Stimulus construction and manipulation checks |
| `judges.py` | Pointwise, pairwise and probe judge calls |
| `llm.py` | Single entry point for model calls, with the on-disk cache |
| `run.py` | Stage runner |
| `analyze.py` | Metrics, tables and figures |
| `docs/` | Problem statement, implementation plan, checklist, decision records, specs and plans |
| `.claude/agents/` | Repository agents: code-explorer, code-architect, code-reviewer |
| `.claude/skills/` | Development-workflow skills (see [its README](.claude/skills/README.md)) |

## Team and contributing

Four contributors share the work across four workstreams: data and risk annotation, stimulus
construction, judges and mitigations, and analysis and reporting. Ownership, tasks, milestones and
open decisions are in the [implementation plan](docs/implementation-plan.md).

Read [AGENTS.md](AGENTS.md) and [CONTRIBUTING.md](CONTRIBUTING.md) before opening a PR. They
cover branching, reviews and the research integrity rules that every change must keep.

## Scope

Single-turn, English-only conversations. The study evaluates judges, not chatbots. The safety
checklist is a practical operationalization, not a full measure of clinical appropriateness.
