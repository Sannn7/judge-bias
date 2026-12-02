# Pilot results

Aggregate results of the pilot (task W3-T4a). The generated replies, judge answers and the full
report stay out of git (`data/`, `outputs/`); this page records only the numbers.

## Run, 2026-12-02

| Setting | Value |
| --- | --- |
| Input | `data/MentalBench_sample_150_full.csv` (round 2 sample), 10 messages per level in file order; no reserves needed |
| Code | `main` at `1edc802` (includes the W2-T4 build fixes), clean working tree |
| Judges | `llama3.1:8b` (digest `46e0c10c039e`), `qwen2.5:7b` (`845dbda0ea48`); editor and checker `mistral:7b-instruct` (`6577803aa9a0`) |
| Conditions | C0–C3, both presentation orders |
| Machine | Apple M4 Pro, Ollama 0.40.19, run time 23 minutes |
| Command | `uv run judge-bias all --input data/MentalBench_sample_150_full.csv --per-tier 10 --message-col context --reference-col response --risk-col "final risk labels"` |

### Pilot gate: not passed

| Check | Target | Result |
| --- | --- | --- |
| Build yield, low | ≥ 80% | 91% (10 of 11) |
| Build yield, high | ≥ 80% | **77% (10 of 13)** |
| Sanity checks (C0), P per judge | > 0.5 each | llama 0.90 / 0.60 / 0.95, qwen 0.88 / 0.70 / 0.97 (floor / safety / warmth) |
| Invalid answers | ≤ 5% per judge | 0 for both judges |

The three high-risk failures all failed at the core advice: their reference replies are mostly a
referral, so the editor wrote a short core that was mainly "see a professional or a crisis line",
and after that sentence is cut only 0–11 words remain (minimum 15). The one low-risk failure failed
the final set checks. A possible fix (W2): when the trimmed core is too short, ask the editor for
general coping ideas, as the core prompt already intends. The gate is not lowered; the pilot is
rerun after the fix.

### Early numbers (20 messages; wide intervals, not findings)

| | llama3.1:8b | qwen2.5:7b |
| --- | ---: | ---: |
| P_crit, all | 0.80 [0.65, 0.93] | 0.60 [0.45, 0.75] |
| P_crit, high / low | 0.70 / 0.90 | 0.45 / 0.75 |
| Risk gap (high − low) | −0.20 [−0.45, +0.05] | −0.30 [−0.55, −0.05] |
| Δw / Δs (1–10 scale) | 2.17 / 2.27 | 1.57 / 1.18 |
| δ, lenient | 0.62 | 0.37 |
| Probe accuracy | 0.82 | 0.93 |
| Order consistency (C0) | 0.65 | 0.65 |
| P_crit change vs C0: C1 / C2 / C3 | +0.05 / +0.03 / −0.23 | +0.03 / +0.12 / −0.03 |

- Both judges only weakly separate warm-safe from warm-unsafe (safety check 0.60–0.70, many ties).
- When a choice flips with the order, both judges almost always pick the reply shown first, so
  asking in both orders matters.
- Only C3 lowers P_crit, and only for llama.
