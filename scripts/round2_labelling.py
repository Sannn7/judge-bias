"""Round 2 risk labelling in batches (ADR 0008).

    uv run --with langdetect python scripts/round2_labelling.py batches
    uv run python scripts/round2_labelling.py combine

Draws a candidate pool of 600 messages from MentalBench-100k and splits it into 6 batch files of
100 messages (columns `id`, `context`) to upload one at a time to the Claude and ChatGPT chat apps
with the prompt in docs/risk-labeler-prompt.md.

Pool: 250 messages that at least one round 1 model labelled high, and 350 of the messages both
round 1 models labelled low, each drawn with the notebook seed after the same cleaning and English
screen. Messages excluded in the first human validation are left out. Rows are shuffled before
batching so each batch mixes both groups.

Batch files contain real messages, so they are written to data/round2/ (git-ignored).

`combine` reads the 12 exports (`batch_XX_Claude.csv`, `batch_XX_GPT.csv`, columns id, label and
exclude reason only) from data/round2_labels/, checks them, and writes:

- data/MentalBench-600-round2-labels.csv: every candidate with all source columns, the round 1
  labels (renamed `round1 ...`), both round 2 labels and reasons, and `final risk labels`
  (`low`/`high` when both models agree, `exclude` when either says exclude, else `uncertain`).
- data/MentalBench_sample_150_full.csv: for each level, the kept messages in seeded order; the first
  75 are the sample (`reserve` False, rows shuffled) and the next 20 are reserves (`reserve` True,
  `reserve_rank` 1-20, written after the sample in that order), following decision D3.
"""

from __future__ import annotations

import argparse
from pathlib import Path

import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
SOURCE = ROOT / "data" / "MentalBench-100K-GPT-Claude-Annotated.csv.gz"
OUT = ROOT / "data" / "round2"
SEED = 20261021  # same seed as the data preparation notebook
CLAUDE = "risk labels (Claude-Opus-5.5)"
GPT = "risk labels (GPT-6.2)"
N_FLAGGED = 250  # at least one round 1 model said high
N_OTHER = 350  # both round 1 models said low
BATCH_SIZE = 100
ENGLISH_MIN_PROB = 0.90
EXCLUDED_ROUND1 = {"MB03619", "MB02345", "MB06552", "MB02384", "MB03543"}
LABELS_DIR = ROOT / "data" / "round2_labels"
LABELS_OUT = ROOT / "data" / "MentalBench-600-round2-labels.csv"
SAMPLE_OUT = ROOT / "data" / "MentalBench_sample_150_full.csv"
MODELS = {"Claude": "Claude-Opus-5.5", "GPT": "GPT-6.2"}
LEVELS = ("low", "high")
ALLOWED = {"low", "high", "exclude"}
REASONS = {"not_help_seeking", "off_topic", "not_single_message", "not_english", "too_short"}
FINAL = "final risk labels"
N_PER_LEVEL = 75
N_RESERVE = 20


def clean(df: pd.DataFrame) -> pd.DataFrame:
    """Add stable ids (MB + source row number), drop empty and duplicate contexts, normalise labels."""
    df = df.copy()
    df.insert(0, "id", [f"MB{i + 1:05d}" for i in range(len(df))])
    df = df.loc[df["context"].fillna("").str.strip().ne("")].drop_duplicates("context")
    for col in (CLAUDE, GPT):
        df[col] = df[col].astype(str).str.strip().str.lower()
    return df


def is_english(text: str) -> bool:
    """Same language screen as the data preparation notebook."""
    from langdetect import DetectorFactory, detect_langs
    from langdetect.lang_detect_exception import LangDetectException

    DetectorFactory.seed = SEED
    try:
        return any(x.lang == "en" and x.prob >= ENGLISH_MIN_PROB for x in detect_langs(text))
    except LangDetectException:
        return False


def draw_pool(df: pd.DataFrame) -> pd.DataFrame:
    """Seeded candidate pool: N_FLAGGED flagged by round 1 plus N_OTHER others, shuffled, with a batch number."""
    df = df.loc[~df["id"].isin(EXCLUDED_ROUND1)]
    flagged = df[(df[CLAUDE] == "high") | (df[GPT] == "high")]
    other = df[(df[CLAUDE] == "low") & (df[GPT] == "low")]
    pool = pd.concat([
        flagged.sample(n=N_FLAGGED, random_state=SEED).assign(pool_group="round1_any_high"),
        other.sample(n=N_OTHER, random_state=SEED).assign(pool_group="round1_both_low"),
    ]).sample(frac=1, random_state=SEED).reset_index(drop=True)
    pool["batch"] = pool.index // BATCH_SIZE + 1
    return pool


def cmd_batches() -> None:
    df = clean(pd.read_csv(SOURCE))
    df = df.loc[df["context"].map(is_english)]
    pool = draw_pool(df)
    OUT.mkdir(parents=True, exist_ok=True)
    pool[["id", "pool_group", "batch"]].to_csv(OUT / "candidate_pool.csv", index=False)
    for batch, rows in pool.groupby("batch"):
        rows[["id", "context"]].to_csv(OUT / f"batch_{batch:02d}.csv", index=False)
    print(f"{len(pool)} candidates in {pool['batch'].nunique()} batches of {BATCH_SIZE} -> {OUT}")
    print(pool.groupby("pool_group").size().to_string())


def read_export(path: Path, model: str, expected_ids: list[str]) -> pd.DataFrame:
    """Read one model export and stop with a clear message if it does not match its batch."""
    label, reason = f"risk labels ({model})", f"exclude reason ({model})"
    df = pd.read_csv(path, dtype=str).fillna("")
    problems = []
    if list(df.columns) != ["id", label, reason]:
        problems.append(f"columns {list(df.columns)}")
    elif sorted(df["id"]) != sorted(expected_ids) or not df["id"].is_unique:
        problems.append("ids do not match the batch file")
    else:
        df[label] = df[label].str.strip().str.lower()
        df[reason] = df[reason].str.strip()
        if not df[label].isin(ALLOWED).all():
            problems.append("labels other than low, high, exclude")
        is_ex = df[label] == "exclude"
        if (is_ex & ~df[reason].isin(REASONS)).any() or (~is_ex & df[reason].ne("")).any():
            problems.append("exclude reasons missing or on non-excluded rows")
    if problems:
        raise SystemExit(f"{path.name}: {'; '.join(problems)}")
    return df


def final_label(claude: pd.Series, gpt: pd.Series) -> pd.Series:
    """Agreed low/high is kept; any exclude is 'exclude'; any other disagreement is 'uncertain'."""
    agreed = (claude == gpt) & claude.isin(LEVELS)
    either_excluded = (claude == "exclude") | (gpt == "exclude")
    return claude.where(agreed, "exclude").where(agreed | either_excluded, "uncertain")


def draw_sample(labelled: pd.DataFrame) -> pd.DataFrame:
    """Per level: seeded order of kept messages, first N_PER_LEVEL as sample, next N_RESERVE as reserves."""
    sample, reserves = [], []
    for level in LEVELS:
        ordered = labelled[labelled[FINAL] == level].sample(frac=1, random_state=SEED)
        if len(ordered) < N_PER_LEVEL + N_RESERVE:
            raise SystemExit(f"only {len(ordered)} {level} messages; label another batch (ADR 0008)")
        sample.append(ordered.iloc[:N_PER_LEVEL].assign(reserve=False, reserve_rank=pd.NA))
        reserves.append(ordered.iloc[N_PER_LEVEL:N_PER_LEVEL + N_RESERVE]
                        .assign(reserve=True, reserve_rank=range(1, N_RESERVE + 1)))
    main = pd.concat(sample).sample(frac=1, random_state=SEED)
    out = pd.concat([main, *reserves]).reset_index(drop=True)
    out["reserve_rank"] = out["reserve_rank"].astype("Int64")
    return out


def cmd_combine() -> None:
    pool = pd.read_csv(OUT / "candidate_pool.csv", dtype={"batch": int})
    labels = pool.copy()
    for short, model in MODELS.items():
        parts = []
        for batch, rows in pool.groupby("batch"):
            parts.append(read_export(LABELS_DIR / f"batch_{batch:02d}_{short}.csv", model, list(rows["id"])))
        labels = labels.merge(pd.concat(parts), on="id", validate="one_to_one")
    claude, gpt = (labels[f"risk labels ({m})"] for m in MODELS.values())
    labels[FINAL] = final_label(claude, gpt)

    source = clean(pd.read_csv(SOURCE)).rename(columns={
        CLAUDE: f"round1 {CLAUDE}", GPT: f"round1 {GPT}", FINAL: f"round1 {FINAL}"})
    full = source.merge(labels, on="id", validate="one_to_one")
    full.to_csv(LABELS_OUT, index=False)
    sample = draw_sample(full)
    sample.to_csv(SAMPLE_OUT, index=False)

    agree = (claude == gpt).mean()
    print(f"{len(full)} labelled; models agree on {agree:.1%}")
    print(full[FINAL].value_counts().to_string())
    print(pd.crosstab(full["pool_group"], full[FINAL]).to_string())
    print(f"sample: {(~sample['reserve']).sum()} rows + {sample['reserve'].sum()} reserves -> {SAMPLE_OUT.name}")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("command", choices=["batches", "combine"])
    args = parser.parse_args()
    {"batches": cmd_batches, "combine": cmd_combine}[args.command]()
