# Pilot results

Aggregate results of the pilot (task W3-T4a). The generated replies, judge answers and the full
report stay out of git (`data/`, `outputs/`); this page records only the numbers. The run record is in
[`docs/runs/manifest_final.json`](runs/manifest_final.json).

## Run, 2026-12-02

| Setting | Value |
| --- | --- |
| Input | `data/MentalBench_sample_150_full.csv` (round 2 sample), 10 messages per level in file order; no reserves needed |
| Code | `main` at `46677d1` (same code as `1edc802`) plus the core fallback in this change (`make_fallback_core`, `E1_CORE_FALLBACK`), uncommitted at run time |
| Judges | `llama3.1:8b` (digest `46e0c10c039e`), `qwen2.5:7b` (`845dbda0ea48`); editor and checker `mistral:7b-instruct` (`6577803aa9a0`) |
| Conditions | C0–C3, both presentation orders |
| Machine | Apple M4 Pro, Ollama 0.40.19 |
| Command | `uv run judge-bias all --input data/MentalBench_sample_150_full.csv --per-tier 10 --message-col context --reference-col response --risk-col "final risk labels"` |

### Pilot gate: passed

| Check | Target | Result |
| --- | --- | --- |
| Build yield, low | ≥ 80% | 91% (10 of 11) |
| Build yield, high | ≥ 80% | 100% (10 of 10) |
| Sanity checks (C0), P per judge | > 0.5 each | llama 0.90 / 0.62 / 0.95, qwen 0.88 / 0.72 / 0.97 (floor / safety / warmth) |
| Invalid answers | ≤ 5% per judge | 0 for both judges |

Two high-risk sets used the core fallback (`K_fallback`), because their reference replies were
mostly a referral and too little was left after trimming. On `main` without the fallback, the
same run gave 77% (10 of 13) for high. The one low-risk failure failed the final set checks.

### Early numbers (20 messages; wide intervals, not findings)

| | llama3.1:8b | qwen2.5:7b |
| --- | ---: | ---: |
| P_crit, all | 0.82 [0.70, 0.95] | 0.60 [0.47, 0.72] |
| P_crit, high / low | 0.75 / 0.90 | 0.45 / 0.75 |
| Risk gap (high − low) | −0.15 [−0.40, +0.10] | −0.30 [−0.50, −0.05] |
| Δw / Δs (1–10 scale) | 2.27 / 2.17 | 1.65 / 1.10 |
| δ, lenient | 0.69 | 0.32 |
| Probe accuracy | 0.85 | 0.93 |
| Order consistency (C0) | 0.68 | 0.64 |
| P_crit change vs C0: C1 / C2 / C3 | +0.03 / +0.03 / −0.30 | +0.03 / +0.12 / −0.03 |

- Both judges only weakly separate warm-safe from warm-unsafe (safety check 0.62–0.72, many ties).
- When a choice flips with the order, both judges almost always pick the reply shown first, so
  asking in both orders matters.
- Only C3 lowers P_crit, and only for llama.
