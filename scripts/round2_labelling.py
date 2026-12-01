"""Round 2 risk labelling in batches (ADR 0008).

    uv run --with langdetect python scripts/round2_labelling.py batches

Draws a candidate pool of 600 messages from MentalBench-100k and splits it into 6 batch files of
100 messages (columns `id`, `context`) to upload one at a time to the Claude and ChatGPT chat apps
with the prompt in docs/risk-labeler-prompt.md.

Pool: 250 messages that at least one round 1 model labelled high, and 350 of the messages both
round 1 models labelled low, each drawn with the notebook seed after the same cleaning and English
screen. Messages excluded in the first human validation are left out. Rows are shuffled before
batching so each batch mixes both groups.

Batch files contain real messages, so they are written to data/round2/ (git-ignored).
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


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("command", choices=["batches"])
    parser.parse_args()
    cmd_batches()
