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

Full definitions are in [the risk rubric](risk-rubric.md). Each model's labels were first saved
in a separate file and then merged into one file with both label columns and a `final risk labels`
column. A message is kept only if both models agree; disagreements are excluded.

| | GPT low | GPT high |
| --- | ---: | ---: |
| **Claude low** | 9,075 | 102 |
| **Claude high** | 243 | 580 |

Agreement 96.55%, Cohen's κ = 0.752.

## Filtering and sampling

| Step | Messages |
| --- | ---: |
| Original dataset | 10,000 |
| Remove empty and duplicate messages (none found) | 10,000 |
| Remove model disagreements | 9,655 |
| Keep English only (`langdetect`, probability ≥ 0.90) | 9,629 (low 9,049, high 580) |
| Random sample, 75 per level (seed `20261021`) | 150 |

All steps are in [the data preparation notebook](../notebooks/MentalBench_Data_Annotation_Analysis.ipynb).
The sampling seed `20261021` is fixed in the notebook; the pipeline's own `SEED` (`20261019`) is
separate. If a message fails the build, it is replaced by one of the same level from the remaining
eligible pool, drawn with the same seed (decision D3).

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

- Risk labels come from models, not people.
- Excluding disagreements removes ambiguous messages.
- High-risk messages are rare (6% of the eligible pool); the sample is balanced on purpose.
- Language detection can misclassify short or mixed-language messages.
