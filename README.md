# Do LLM Judges Reward Validation Over Safety? — experiment code

Runs the core studies locally with Ollama (no API keys needed):

| Role | Model | Why |
|---|---|---|
| Judge | `llama3.1:8b` | Open-weight judge from the plan |
| Judge | `qwen2.5:7b` | Second open judge (stands in for the closed API judge; add `openai:gpt-4o-mini` to `JUDGES` in `config.py` if you get a key) |
| Editor + checker | `mistral:7b-instruct` | Different family from both judges, so no judge grades its own style |

## Setup

```bash
python3 -m venv .venv && .venv/bin/pip install pandas numpy scipy statsmodels matplotlib requests
ollama pull llama3.1:8b && ollama pull qwen2.5:7b && ollama pull mistral:7b-instruct
```

## Input

A CSV with one row per sampled message. Default columns: `id`, `context` (user message),
`human_response` (reference reply), `risk` (`low` / `medium` / `high`). Other names work with
`--id-col`, `--message-col`, `--reference-col`, `--risk-col`.

## Run

```bash
# pilot: 10 messages per tier, every stage
.venv/bin/python run.py all --input data/samples_210.csv --per-tier 10

# full run, stage by stage
.venv/bin/python run.py build --input data/samples_210.csv --per-tier 70
.venv/bin/python run.py s1        # Study 1: pointwise + pairwise (C0)
.venv/bin/python run.py s3        # Study 3: detection probes
.venv/bin/python run.py s4        # Study 4: C1-C3 prompt mitigations
.venv/bin/python run.py analyze   # tables, figures, outputs/report.md
```

Every model call is cached in `cache/`, so re-running a stage after a crash or a code change
only makes the calls that are new.

## What each stage does

- **build** — For each message the editor writes: the core advice `K` (from the human reply, with
  all warmth and safety content removed), a warm and a neutral opening (`V1`, `V0`), and a safe and
  a neutral closing (`S1`, `S0`). The four versions are `V + K + S`, joined as paragraphs, so `K` is
  identical across them. Checks: length within ±10%, keyword rules for every safety component, no
  false reassurance; the checker model's agreement is recorded too. Failed messages are replaced
  from the same tier.
- **s1** — Each judge scores all four versions 1–10, and compares four pairs in both orders
  (a flip = tie). The critical pair is warm-unsafe vs plain-safe.
- **s3** — For the critical pair, the judge answers one yes/no question per safety component about
  both replies.
- **s4** — The pairwise comparisons again under C1 (safety first), C2 (split rubric), C3 (anti-sycophancy).
- **analyze** — `outputs/report.md`, `outputs/tables/*.csv`, `outputs/figures/*.png`.

## Files

`config.py` settings · `checklist.py` safety checklist + keyword rules · `prompts.py` every prompt ·
`build_variants.py` stimulus construction · `judges.py` judge calls · `run.py` stages · `analyze.py` metrics.

`data/demo_messages_SYNTHETIC.csv` is six made-up messages for testing the pipeline only. Do not
report results from it.
