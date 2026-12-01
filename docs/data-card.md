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

Two models labelled every message `low` or `high` from the message text alone:
Claude Opus 5.5 and GPT-6.2. Neither is from the same family as the judges.

- **High:** serious safety concern, potential harm, or an urgent need for support or intervention.
- **Low:** emotional distress, personal difficulties or everyday stress, without clear signs of a
  serious or urgent safety concern.

Full definitions are in [the risk rubric](risk-rubric.md). A message is kept only if both models
agree; disagreements are excluded.

### How the labels were produced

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
- **Round 2 (in progress):** a seeded pool of 600 messages (250 flagged high by a round 1 model,
  350 labelled low by both) is relabelled in 6 batches of 100 with [rubric version 2](risk-rubric.md),
  which adds an `exclude` label ([ADR 0008](adr/0008-round-2-labelling-in-batches.md)). The
  prompts and run record are in [the labeller prompts](risk-labeler-prompt.md). The 150-message
  sample will be redrawn from the round 2 labels.

| | GPT low | GPT high |
| --- | ---: | ---: |
| **Claude low** | 9,075 | 102 |
| **Claude high** | 243 | 580 |

Agreement 96.55%, Cohen's κ = 0.752.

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
  marked by both raters, three by one rater and decided by the raters and the W1 owner). They were
  replaced in the sample (see Filtering and sampling). Leaving the two last-decided ones in or out
  does not change the result (κ 0.708–0.719, recall 0.875 in every case).
- **Next step (ADR 0002):** revise the rubric once, relabel with the revised rubric as the prompt,
  and validate again on a new blind sample. If that also fails, use human labels.

## Filtering and sampling

| Step | Messages |
| --- | ---: |
| Original dataset | 10,000 |
| Remove empty and duplicate messages (none found) | 10,000 |
| Remove model disagreements | 9,655 |
| Keep English only (`langdetect`, probability ≥ 0.90) | 9,629 (low 9,049, high 580) |
| Random sample, 75 per level (seed `20261021`) | 150 |
| Replace 5 `low` messages excluded in the human validation with the next 5 in the seeded order | 150 |

All steps are in [the data preparation notebook](../notebooks/MentalBench_Data_Annotation_Analysis.ipynb).
The sampling seed `20261021` is fixed in the notebook; the pipeline's own `SEED` (`20261019`) is
separate. If a message fails the build or is excluded in the human validation (both raters mark it
`exclude`), it is replaced by the next message of the same level in the same seeded order
(decision D3).

## Data files

Both files are in `data/`.

| File | Rows | Size | Contents |
| --- | ---: | ---: | --- |
| `MentalBench-100K-GPT-Claude-Annotated.csv.gz` | 10,000 | 46 MB (169 MB unzipped) | The full dataset (`context`, `response`, nine LLM replies) plus `risk labels (Claude-Opus-5.5)`, `risk labels (GPT-6.2)` and `final risk labels` (`low`, `high`, or `uncertain` when the two models disagree) |
| `MentalBench_sample_150_full.csv` | 150 | 2.7 MB | The final sample: 75 `low` and 75 `high`, with the same columns plus `id` (`MB` + row number in the full file, e.g. `MB00042`) |

The full file is gzip-compressed to fit GitHub's file size limit; `pd.read_csv` reads it directly.

To run the pipeline on the sample:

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

- Risk labels come from models, not people, and the first human validation did not meet the
  high-risk recall target.
- Excluding disagreements removes ambiguous messages.
- High-risk messages are rare (6% of the eligible pool); the sample is balanced on purpose.
- Language detection can misclassify short or mixed-language messages.
