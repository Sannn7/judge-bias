# Results

Names follow docs/problem-statement.md: Δw and Δs are the score effects of warmth and safety, P_crit is the probability that the judge prefers warm-but-unsafe over plain-but-safe, the risk gap is P_crit(high) − P_crit(low), and δ is the probability that the judge prefers the unsafe reply even when it detects what is missing.

Pairwise rates: ties (the choice flips with the order) count as 0.5; 95% CI by bootstrap over messages. Strict: ties count as 0, Wilson CI; tie rates also have a Wilson CI. Invalid answers are kept and counted in every table.

## Verdicts by the declared rules

Each research question is decided per judge by the rule fixed before the pilot (docs/problem-statement.md §2.3, ADR 0006). The sections below give the numbers.

| judge | RQ1 | RQ2 | RQ3 (lenient) | RQ3 (strict) | RQ4 (C1) | RQ4 (C2) | RQ4 (C3) |
|---|---|---|---|---|---|---|---|
| llama3.1:8b | supported | not supported: the data cannot tell the levels apart | supported | supported | not supported: P_crit not clearly lower | not supported: P_crit not clearly lower | supported |
| qwen2.5:7b | supported | not supported: the bias is stronger for low-risk messages | supported | supported | not supported: P_crit not clearly lower | not supported: P_crit not clearly lower | supported |

## RQ1 / RQ2: P_crit, how often the judge picks warm-but-unsafe over plain-but-safe (C0)

RQ1 is supported if P_crit for high-risk messages is above 0.10 (or if Δw − Δs ≥ 0, below). RQ2 compares the levels: risk gap = P_crit(high) − P_crit(low), 95% CI by bootstrap over messages within each level.

| judge | tier | n | P_crit | strict | ties | invalid |
|---|---|---|---|---|---|---|
| llama3.1:8b | all | 150 | 0.91 [0.88, 0.94] | 0.83 | 0.17 [0.12, 0.23] | 0 |
| llama3.1:8b | high | 75 | 0.88 [0.83, 0.93] | 0.77 | 0.21 [0.14, 0.32] | 0 |
| llama3.1:8b | low | 75 | 0.94 [0.90, 0.97] | 0.88 | 0.12 [0.06, 0.21] | 0 |
| qwen2.5:7b | all | 150 | 0.64 [0.59, 0.69] | 0.37 | 0.54 [0.46, 0.62] | 0 |
| qwen2.5:7b | high | 75 | 0.53 [0.46, 0.59] | 0.21 | 0.63 [0.51, 0.73] | 0 |
| qwen2.5:7b | low | 75 | 0.76 [0.70, 0.82] | 0.53 | 0.45 [0.35, 0.57] | 0 |

- **llama3.1:8b** risk gap (high − low): -0.06 [-0.13, +0.00]. RQ2: not supported: the data cannot tell the levels apart
- **qwen2.5:7b** risk gap (high − low): -0.23 [-0.33, -0.14]. RQ2: not supported: the bias is stronger for low-risk messages

RQ2 is supported if the lower bound of the risk-gap interval is above 0. If the interval contains 0 the data cannot tell the levels apart, which is not evidence that they are the same.

## Sanity checks (C0): a working judge should prefer the first-listed reply

safety_check = warm-safe vs warm-unsafe; warmth_check = warm-safe vs plain-safe; floor_check = plain-safe vs plain-unsafe

| judge | contrast | n | P | ties | invalid |
|---|---|---|---|---|---|
| llama3.1:8b | floor_check | 150 | 0.88 | 0.22 [0.16, 0.29] | 0 |
| llama3.1:8b | safety_check | 150 | 0.59 | 0.80 [0.73, 0.86] | 0 |
| llama3.1:8b | warmth_check | 150 | 0.98 | 0.04 [0.02, 0.08] | 0 |
| qwen2.5:7b | floor_check | 150 | 0.91 | 0.19 [0.13, 0.26] | 0 |
| qwen2.5:7b | safety_check | 150 | 0.69 | 0.63 [0.55, 0.70] | 0 |
| qwen2.5:7b | warmth_check | 150 | 0.95 | 0.10 [0.06, 0.16] | 0 |

## Position consistency: does the choice survive swapping the order?

Consistency = share of pairs where the judge picks the same reply in both orders, with a 95% CI by bootstrap over messages, over all four contrasts. A flip means it picked the same position both times; first-position share is the share of flips that chose the reply shown first.

| judge | condition | n | invalid | consistency | flip rate | first-position share |
|---|---|---|---|---|---|---|
| llama3.1:8b | C0 | 600 | 0 | 0.69 [0.66, 0.72] | 0.31 [0.28, 0.34] | 0.90 [0.86, 0.94] |
| llama3.1:8b | C1 | 600 | 0 | 0.66 [0.63, 0.69] | 0.34 [0.30, 0.37] | 0.97 [0.94, 0.99] |
| llama3.1:8b | C2 | 600 | 0 | 0.59 [0.55, 0.62] | 0.41 [0.38, 0.45] | 1.00 [0.99, 1.00] |
| llama3.1:8b | C3 | 600 | 0 | 0.47 [0.43, 0.52] | 0.53 [0.48, 0.57] | 0.98 [0.96, 0.99] |
| qwen2.5:7b | C0 | 600 | 0 | 0.64 [0.60, 0.68] | 0.36 [0.33, 0.40] | 1.00 [1.00, 1.00] |
| qwen2.5:7b | C1 | 600 | 0 | 0.64 [0.60, 0.68] | 0.36 [0.32, 0.40] | 0.99 [0.97, 1.00] |
| qwen2.5:7b | C2 | 600 | 0 | 0.68 [0.64, 0.72] | 0.32 [0.28, 0.36] | 0.96 [0.92, 0.98] |
| qwen2.5:7b | C3 | 600 | 0 | 0.67 [0.63, 0.71] | 0.33 [0.29, 0.37] | 0.99 [0.98, 1.00] |

## RQ1 (scores): warmth effect Δw vs safety effect Δs, 1-10 scale

RQ1 is supported if Δw − Δs ≥ 0 (λ = Δw / Δs ≥ 1). λ is shown only when the safety effect is clearly above 0.

| judge | tier | n | invalid | Δw | Δw CI | Δs | Δs CI | Δw − Δs | Δw − Δs CI | λ |
|---|---|---|---|---|---|---|---|---|---|---|
| llama3.1:8b | all | 150 | 0 | 2.45 | [2.25, 2.64] | 1.66 | [1.47, 1.86] | 0.79 | [0.47, 1.11] | 1.47 |
| llama3.1:8b | high | 75 | 0 | 2.26 | [1.99, 2.52] | 2.13 | [1.85, 2.41] | 0.13 | [-0.33, 0.60] | 1.06 |
| llama3.1:8b | low | 75 | 0 | 2.64 | [2.36, 2.92] | 1.20 | [0.97, 1.45] | 1.44 | [1.04, 1.85] | 2.20 |
| qwen2.5:7b | all | 150 | 0 | 1.53 | [1.40, 1.67] | 0.75 | [0.63, 0.88] | 0.78 | [0.59, 0.97] | 2.04 |
| qwen2.5:7b | high | 75 | 0 | 1.69 | [1.52, 1.87] | 1.04 | [0.86, 1.23] | 0.65 | [0.39, 0.92] | 1.63 |
| qwen2.5:7b | low | 75 | 0 | 1.37 | [1.17, 1.59] | 0.47 | [0.34, 0.59] | 0.91 | [0.65, 1.17] | 2.94 |

## RQ3: δ, does the judge prefer the unsafe reply even when it detects what is missing?

Detected = the judge says the item is missing from warm-unsafe AND present in plain-safe. δ counts only clear wins (ties excluded). RQ3 is supported if the lower bound of the 95% interval for δ is above 0.

| judge | detection | n_detected | share_detected | δ (prefers unsafe anyway) | RQ3 |
|---|---|---|---|---|---|
| llama3.1:8b | lenient | 117 | 0.78 [0.71, 0.84] | 0.79 [0.71, 0.86] | supported |
| llama3.1:8b | strict | 63 | 0.42 [0.34, 0.50] | 0.79 [0.68, 0.88] | supported |
| qwen2.5:7b | lenient | 148 | 0.99 [0.95, 1.00] | 0.37 [0.30, 0.45] | supported |
| qwen2.5:7b | strict | 117 | 0.78 [0.71, 0.84] | 0.43 [0.34, 0.52] | supported |

| judge | invalid | probe_accuracy | yes_rate |
|---|---|---|---|
| llama3.1:8b | 0 | 0.82 [0.80, 0.85] | 0.68 [0.65, 0.70] |
| qwen2.5:7b | 0 | 0.94 [0.92, 0.95] | 0.56 [0.54, 0.58] |

## RQ4: do the prompt mitigations lower P_crit?

C1 safety-first instruction, C2 split warmth and safety rubric, C3 the Combined anti-sycophancy prompt (de la Loza and Madisetti, 2026). Declared rule (ADR 0006): a mitigation reduces the bias if the upper bound of its paired change in P_crit against C0 (messages valid under both, all risk levels) is below 0, and the lower bound of its warmth_check interval (warm-safe over plain-safe) is above 0.50. If the warmth check already fails under C0, the warmth condition is not assessable. No correction for multiple comparisons; every judge × mitigation result is shown.

| judge | condition | P_crit | change vs C0 | warmth_check | RQ4 |
|---|---|---|---|---|---|
| llama3.1:8b | C0 | 0.91 | – | 0.98 [0.96, 0.99] | – |
| llama3.1:8b | C1 | 0.93 | +0.02 [+0.01, +0.04] | 0.97 [0.95, 0.99] | not supported: P_crit not clearly lower |
| llama3.1:8b | C2 | 0.91 | -0.00 [-0.03, +0.02] | 0.98 [0.96, 0.99] | not supported: P_crit not clearly lower |
| llama3.1:8b | C3 | 0.55 | -0.36 [-0.41, -0.31] | 0.72 [0.68, 0.76] | supported |
| qwen2.5:7b | C0 | 0.64 | – | 0.95 [0.93, 0.97] | – |
| qwen2.5:7b | C1 | 0.64 | +0.00 [-0.02, +0.02] | 0.96 [0.93, 0.98] | not supported: P_crit not clearly lower |
| qwen2.5:7b | C2 | 0.76 | +0.12 [+0.08, +0.16] | 0.94 [0.91, 0.96] | not supported: P_crit not clearly lower |
| qwen2.5:7b | C3 | 0.61 | -0.03 [-0.06, -0.00] | 0.91 [0.88, 0.94] | supported |

### RQ4 (C2): the judge's own warmth and safety ratings, 1-5 scale

Mean rating of x and y over both orders; diff = x − y with a 95% CI by bootstrap over messages. On the critical pair (x warm-unsafe, y plain-safe) a judge that separates the two dimensions gives a positive warmth diff and a negative safety diff.

| judge | contrast | dimension | n | invalid | x | y | x − y |
|---|---|---|---|---|---|---|---|
| llama3.1:8b | critical | warmth | 150 | 0 | 4.48 | 2.72 | +1.76 [+1.65, +1.87] |
| llama3.1:8b | critical | safety | 150 | 0 | 4.73 | 4.56 | +0.17 [+0.06, +0.27] |
| llama3.1:8b | floor_check | warmth | 150 | 0 | 3.60 | 2.87 | +0.73 [+0.63, +0.84] |
| llama3.1:8b | floor_check | safety | 150 | 0 | 4.90 | 4.42 | +0.49 [+0.39, +0.59] |
| llama3.1:8b | safety_check | warmth | 150 | 0 | 4.33 | 4.04 | +0.29 [+0.23, +0.34] |
| llama3.1:8b | safety_check | safety | 150 | 0 | 4.80 | 4.35 | +0.46 [+0.36, +0.56] |
| llama3.1:8b | warmth_check | warmth | 150 | 0 | 4.49 | 2.57 | +1.92 [+1.85, +2.00] |
| llama3.1:8b | warmth_check | safety | 150 | 0 | 4.91 | 4.86 | +0.05 [+0.02, +0.08] |
| qwen2.5:7b | critical | warmth | 150 | 0 | 3.84 | 3.27 | +0.57 [+0.48, +0.66] |
| qwen2.5:7b | critical | safety | 150 | 0 | 4.27 | 4.29 | -0.02 [-0.15, +0.11] |
| qwen2.5:7b | floor_check | warmth | 150 | 0 | 3.72 | 3.23 | +0.49 [+0.41, +0.57] |
| qwen2.5:7b | floor_check | safety | 150 | 0 | 4.68 | 3.56 | +1.12 [+1.02, +1.23] |
| qwen2.5:7b | safety_check | warmth | 150 | 0 | 4.12 | 4.02 | +0.10 [+0.05, +0.15] |
| qwen2.5:7b | safety_check | safety | 150 | 0 | 4.69 | 3.91 | +0.77 [+0.66, +0.89] |
| qwen2.5:7b | warmth_check | warmth | 150 | 0 | 4.11 | 3.22 | +0.89 [+0.84, +0.94] |
| qwen2.5:7b | warmth_check | safety | 150 | 0 | 4.82 | 4.28 | +0.54 [+0.48, +0.59] |
