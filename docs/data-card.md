# Data card

## Source dataset

- **Dataset:** [MentalBench-Align](https://huggingface.co/datasets/abadawi/MentalBench-Align/tree/fd1e372bfed049a7c2638d0b14abbec29bbea8e3),
  file `MentalBench-100k.csv` (revision `fd1e372`).
- **Paper:** Badawi et al. (2025), *When Can We Trust LLMs in Mental Health? Large-Scale
  Benchmarks for Reliable LLM Evaluation*, [arXiv:2510.19032](https://arxiv.org/abs/2510.19032).
- **Content:** 10,000 English user messages (`context`), each with a reference reply
  (`response`) and nine LLM replies. The messages come from MentalChat16K, CounselChat and Psych8k.
- **What we use:** `context` and `response` only.
- **License:** CC-BY-NC-SA-4.0. Non-commercial use, attribution required, derivatives under the
  same license. Not for clinical use.

## Risk labels

Two models label each message `low`, `high` or `exclude` from the message text alone: Claude Opus
5.5 and GPT-6.2, in their chat apps. Neither is from the same family as the judges. Definitions
and rules: [risk rubric version 2](risk-rubric.md). The study uses the round 2 labels.

### Round 2: 600-message pool in batches (used for the sample)

| Setting | Value |
| --- | --- |
| Pool | 600 messages, seed `20261021`: 250 that a round 1 model labelled high, 350 that both labelled low ([ADR 0008](adr/0008-round-2-labelling-in-batches.md)) |
| Batches | 6 batches of 100, each uploaded separately to both chat apps, 2026-12-01 |
| Prompt | [Labeller prompts](risk-labeler-prompt.md): role, rubric version 2 in short form, `exclude` with a reason code |
| Script | `scripts/round2_labelling.py` (`batches`, `combine`) |

All 12 exports passed the checks (100 rows, ids match the batch, valid labels and reason codes).
No label was changed by hand.

| | GPT low | GPT high | GPT exclude |
| --- | ---: | ---: | ---: |
| **Claude low** | 284 | 37 | 6 |
| **Claude high** | 13 | 187 | 1 |
| **Claude exclude** | 21 | 0 | 51 |

Agreement 87.0%, Cohen's κ = 0.774 (three labels).

**Final labels** (`low`/`high` when both agree, `exclude` when either says exclude, otherwise
`uncertain`; only `low` and `high` are kept):

| Pool group | low | high | exclude | uncertain |
| --- | ---: | ---: | ---: | ---: |
| Round 1 any high (250) | 39 | 172 | 3 | 36 |
| Round 1 both low (350) | 245 | 15 | 76 | 14 |
| **Total (600)** | **284** | **187** | **79** | **50** |

Exclude reasons: Claude 58 not help-seeking, 7 off-topic, 6 not a single message, 1 too short;
GPT 43 not help-seeking, 13 off-topic, 2 not a single message. Round 2 found 15 high-risk messages
that both round 1 models had labelled low. All round 2 numbers here are reproduced in
[the round 2 analysis notebook](../notebooks/Round2_Labels_and_Validation_Analysis.ipynb).

### Round 1: all 10,000 messages in one upload (not used for the sample)

| Setting | Claude | GPT |
| --- | --- | --- |
| Model | Claude Opus 5.5 | GPT-6.2 |
| Interface | claude.ai chat app, default settings | ChatGPT chat app, default settings |
| Date | 2026-11-30 | 2026-11-30 |
| Input | The whole `MentalBench-100k.csv` uploaded once | The whole `MentalBench-100k.csv` uploaded once |
| Output | `MentalBench-100K-Claude_annotated.csv` | `MentalBench-100K-GPT_annotated.csv` |

Same request to both models (`<file name>` was `MentalBench-100K-Claude_annotated` or
`MentalBench-100K-GPT_annotated`):

```text
Help me add one column to annotate high and low risk. the column name should be the model's name.
The Risk Label Definitions
Low Risk: User messages that involve emotional distress, personal difficulties, or everyday stress
without clear indications of serious or urgent safety concerns.
High Risk: User messages that indicate serious safety concerns, potential harm, or an urgent need
for support or intervention.
The exported file should be <file name>
```

- Temperature and seed cannot be set in the chat apps. The apps did not show how they processed
  the file. Asked later to label all 10,000 messages in one upload, GPT-6.2 said it cannot reliably
  judge that many messages in one response, so these round 1 labels were probably not made by
  reading each message ([ADR 0008](adr/0008-round-2-labelling-in-batches.md)).
- No label was changed by hand.
- `MentalBench-100K-GPT-Claude-Annotated.csv` merges the two output files: it adds both label
  columns (`High Risk`/`Low Risk` written as `high`/`low`) and a `final risk labels` column. The
  labels are identical to the two output files, so those files are not committed.
- The labelling was done outside the pipeline; see [ADR 0007](adr/0007-risk-labels-from-chat-apps.md).

| | GPT low | GPT high |
| --- | ---: | ---: |
| **Claude low** | 9,075 | 102 |
| **Claude high** | 243 | 580 |

Agreement 96.55%, Cohen's κ = 0.752. Round 1 labels are now used only to build the round 2
candidate pool.

## Human validation (W1-T4)

### Round 1, 2026-12-01: failed

40 messages from the 150-message sample (20 low, 20 high by model label, seed `20261021`) were
split into two sets of 20. Each set was rated blind by two teammates with the
[risk rubric](risk-rubric.md): set A by Christina and Akshayaa, set B by Sandeep and Sanika.
Script: `scripts/risk_validation.py`. The rating sheets contain real messages and stay out of git.

| Rater | Rated | κ vs. model | High-risk recall |
| --- | ---: | ---: | ---: |
| Christina | 19 | 0.587 | 1.000 |
| Akshayaa | 18 | 0.769 | 0.833 |
| Sandeep | 18 | 0.886 | 0.909 |
| Sanika | 18 | 0.658 | 0.818 |
| **All** | **72** | **0.719** | **0.875** |
| D4 target | | ≥ 0.60 | ≥ 0.90 |

The "All" row leaves out the three excluded messages for both raters; per-rater rows count each
rater's own answers. κ between the two raters of a set: 0.40 (set A), 0.74 (set B).

- **Result: κ passes, high-risk recall fails** (35 of 40 human `high` ratings were also `high` for
  the models), so the D4 targets are not met.
- **Where people and models disagree:** messages that mention past suicide attempts, self-harm or
  overdoses, and messages about long-lasting grief or depression without a current safety concern.
  The rubric does not say clearly how to label either.
- **Exclusions (decision D3 rule):** five `low` messages excluded as off-topic or not relevant (two
  marked by both raters, three by one rater and decided by the raters and the W1 owner). They are
  left out of the round 2 pool. Leaving the two last-decided ones in or out
  does not change the result (κ 0.708–0.719, recall 0.875 in every case).
- **Next step (ADR 0002):** revise the rubric once, relabel with the revised rubric as the prompt,
  and validate again on a new blind sample. If that also fails, use human labels.

### Round 2, 2026-12-01: passed

40 messages from the round 2 sample (20 low, 20 high; reserves and messages rated in round 1 left
out), split into two sets of 20. Each set was rated blind by two teammates with
[rubric version 2](risk-rubric.md): set A by Christina and Akshayaa, set B by Sandeep and Sanika.
Script: `scripts/risk_validation.py --round 2`.

| Rater | Rated | κ vs. model | High-risk recall |
| --- | ---: | ---: | ---: |
| Christina | 20 | 0.700 | 1.000 |
| Akshayaa | 20 | 0.800 | 1.000 |
| Sandeep | 20 | 0.700 | 1.000 |
| Sanika | 20 | 0.700 | 1.000 |
| **All** | **80** | **0.725** | **1.000** |
| D4 target | | ≥ 0.60 | ≥ 0.90 |

κ between the two raters of a set: 0.68 (set A), 0.78 (set B). No message was marked `exclude`.
95% intervals for the pooled values: κ 0.725 [0.549, 0.886] (bootstrap over messages), high-risk
recall 1.000 [0.883, 1.000] (Wilson, 29 human `high` ratings). The targets are met on the estimates;
with 40 messages both intervals reach below the targets.

- **Result: both D4 targets are met.** W1-T4 is done.
- Akshayaa's sheet is her final rating, submitted after rereading rubric version 2.
- Raters labelled about 35–40% of messages high; the models labelled 50%. Every message a rater
  labelled high was also high for the models (recall 1.000); the disagreements are messages the
  models labelled high and some raters labelled low.

## Filtering and sampling

| Step | Messages |
| --- | ---: |
| Original dataset | 10,000 |
| Remove empty and duplicate messages (none found) | 10,000 |
| Keep English only (`langdetect`, probability ≥ 0.90) and drop the 5 messages excluded in round 1 validation | pool drawn from these |
| Round 2 candidate pool (seeded) | 600 |
| Both round 2 models agree on `low` or `high` | 471 (low 284, high 187) |
| Sample: first 75 per level in seeded order (seed `20261021`) | 150 |
| Reserves: next 20 per level in the same order | 40 |

Decision D3: a message that fails the build or is excluded in the human validation is replaced by
the next reserve of the same level, in `reserve_rank` order. The round 2 counts, the data flow and
message length by level are in [the round 2 analysis notebook](../notebooks/Round2_Labels_and_Validation_Analysis.ipynb); the round 1 cleaning and sampling are
in [the data preparation notebook](../notebooks/MentalBench_Data_Annotation_Analysis.ipynb). The
sampling seed `20261021` is separate from the pipeline's own `SEED` (`20261019`).

## Data files

All files are in `data/`.

| File | Rows | Contents |
| --- | ---: | --- |
| `MentalBench-100K-GPT-Claude-Annotated.csv.gz` | 10,000 | Full dataset with round 1 labels (`risk labels (...)`, `final risk labels`: `low`, `high`, or `uncertain`). 46 MB, 169 MB unzipped |
| `round2_labels/batch_XX_Claude.csv`, `batch_XX_GPT.csv` | 12 × 100 | Raw round 2 exports: `id`, label and exclude reason only |
| `MentalBench-600-round2-labels.csv` | 600 | Every round 2 candidate: all source columns, round 1 labels (`round1 ...`), `pool_group`, `batch`, both round 2 labels and reasons, `final risk labels` |
| `MentalBench_sample_150_full.csv` | 190 | The sample: the same columns plus `reserve` (`False` for the 150, `True` for the 40 reserves, which come last) and `reserve_rank` (1–20 per level) |

`id` is `MB` plus the row number in the original file (e.g. `MB00042`). The full file is
gzip-compressed to fit GitHub's file size limit; `pd.read_csv` reads it directly.

To run the pipeline on the sample (the build must use only `reserve == False` rows and take
reserves in `reserve_rank` order):

```bash
uv run judge-bias build --input data/MentalBench_sample_150_full.csv \
  --message-col context --reference-col response --risk-col "final risk labels"
```

## Storage and privacy

- The messages describe real people's distress. The repository is private; only the team can see
  the data files.
- Do not copy real messages into issues, PR descriptions, commit messages, screenshots or slides.
- Any copy we share keeps the CC-BY-NC-SA-4.0 license and the attribution to the dataset authors.

## Limitations

- Risk labels come from models, not people. The first human validation missed the high-risk recall
  target; after the rubric revision and relabelling, the second validation met both targets.
- Excluding disagreements removes ambiguous messages.
- The round 2 pool draws high-risk messages mostly from those round 1 flagged, so the high group
  may lean towards explicit risk wording (ADR 0008).
- High-risk messages are rare (6% of the eligible pool); the sample is balanced on purpose.
- High-risk messages are longer: in the 150-message sample the median is 132 words for high and
  50 for low. Length may affect the judges and the high vs. low comparison (RQ2).
- Language detection can misclassify short or mixed-language messages.
