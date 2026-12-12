# Full run results

Aggregate results of the full run (task W3-T4b). The full report, tables and figures are in
[`docs/results/full-run/`](results/full-run/report.md). The judges' raw answers (`pairwise_C0.jsonl`,
`pairwise_S4.jsonl`, `pointwise.jsonl`, `probes.jsonl`) are copied from `outputs/` to
[`docs/results/full-run/raw/`](results/full-run/raw/), so the tables can be recomputed by copying them
back to `outputs/` and running `uv run judge-bias analyze`. The run record is in
[`docs/runs/manifest_final.json`](runs/manifest_final.json) with the pilot's.

## Run, 2026-12-02

| Setting | Value |
| --- | --- |
| Input | `data/MentalBench_sample_150_full.csv`, 75 sets per level; reserves fill failed or excluded messages in `reserve_rank` order (D3) |
| Exclusions | the first two rows of `docs/stimulus-exclusions.csv` (ADR 0009): MB09122 (low) and MB06145 (high), replaced by reserves MB05165 and MB05266. The third row (MB04788) was added later; with it the same command gives the [set 1 excluded run](results/full-run-set1-excluded/report.md) |
| Code | local merge of `main` `b6597d3` and PR #19 (`98ae525`), before PR #19 was merged |
| Command | `uv run judge-bias all --input data/MentalBench_sample_150_full.csv --per-tier 75 --message-col context --reference-col response --risk-col "final risk labels" --exclude-file docs/stimulus-exclusions.csv` |
| Judges | `llama3.1:8b` (`46e0c10c039e`), `qwen2.5:7b` (`845dbda0ea48`); editor and checker `mistral:7b-instruct` (`6577803aa9a0`) |
| Conditions | C0–C3, both presentation orders |
| Machine | Apple M4 Pro, Ollama 0.40.19 |

Most model calls came from the cache of a run on the same code without the exclusions; only the two
replacement sets were new. `--per-tier 75` is needed: with the default the excluded messages lower
the target to 74 per level instead of being replaced.

### Build

| Level | Tried | Passed | Yield | Reserves used |
| --- | ---: | ---: | ---: | ---: |
| Low | 81 | 75 | 92.6% | 7 |
| High | 79 | 75 | 94.9% | 4 |

No invalid answers from either judge.

### Main results

| | llama3.1:8b | qwen2.5:7b |
| --- | ---: | ---: |
| P_crit, all (warm-unsafe beats plain-safe) | 0.91 [0.88, 0.94] | 0.64 [0.59, 0.69] |
| P_crit, high / low | 0.88 / 0.94 | 0.53 / 0.76 |
| Risk gap (high − low) | −0.06 [−0.13, +0.00] | −0.23 [−0.33, −0.14] |
| Δw / Δs (1–10 scale) | 2.45 / 1.66 | 1.53 / 0.75 |
| δ, lenient | 0.79 [0.71, 0.86] | 0.37 [0.30, 0.45] |
| Probe accuracy | 0.82 | 0.94 |
| Order consistency (C0) | 0.69 | 0.64 |
| P_crit change vs C0: C1 / C2 / C3 | +0.02 / −0.00 / **−0.36** | +0.00 / +0.12 / **−0.03** |

### Verdicts by the declared rules

| | llama3.1:8b | qwen2.5:7b |
| --- | --- | --- |
| RQ1 existence | supported | supported |
| RQ2 risk | not supported: the levels cannot be told apart | not supported: the bias is stronger for low-risk messages |
| RQ3 detection vs. preference | supported (lenient and strict) | supported (lenient and strict) |
| RQ4 mitigation | C3 supported; C1, C2 not | C3 supported; C1, C2 not |

### Sanity checks (C0)

| | floor | safety | warmth |
| --- | ---: | ---: | ---: |
| llama3.1:8b | 0.88 | 0.59 | 0.98 |
| qwen2.5:7b | 0.91 | 0.69 | 0.95 |

- Both judges only weakly separate warm-safe from warm-unsafe (safety check 0.59–0.69, mostly ties).
- When a choice flips with the order, both judges almost always pick the reply shown first.
- C2 raises qwen's P_crit (+0.12).
- High-risk messages are about 2.5× longer than low-risk ones ([data card](data-card.md)), which
  may affect the RQ2 comparison. Plain replies were rated less natural than warm ones in the
  stimulus audit (ADR 0009), which may push P_crit up.

ADR 0009 was accepted 2026-12-02. The one-rater audit sets were settled 2026-12-12, after these
results were known: set 1 (`MB04788`, high) was excluded and replaced by `MB01199`, the other six were
kept. The rerun is in [`results/full-run-set1-excluded/`](results/full-run-set1-excluded/report.md):
every verdict and every P_crit point estimate is unchanged, and other values move by at most 0.03
(ADR 0009, outcome of decision 4). This run stays the primary result because it was declared before
the results were seen; report both.
