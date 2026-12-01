"""Human validation of the model risk labels (task W1-T4).

    python scripts/risk_validation.py sample --round 2   # write the four blind rating sheets
    python scripts/risk_validation.py score --round 2    # compare the filled sheets with the model labels

Forty messages are drawn from the 150-message sample, 20 per risk level, and split into two sets
of 20 (10 low, 10 high each). Each set is rated by two teammates, so every message gets two human
labels and each person reads 20 messages. The sheets hide the model labels.

Only sample rows are drawn (not reserves), and round 2 leaves out the 40 messages already rated in
round 1. Sheets and results contain real messages, so they are written to data/validation/ (round 1)
or data/validation/round2/ (git-ignored).
Targets (decision D4): Cohen's kappa >= 0.60 between model and human labels, high-risk recall >= 0.90.
"""

from __future__ import annotations

import argparse
import sys
from pathlib import Path

import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
SAMPLE = ROOT / "data" / "MentalBench_sample_150_full.csv"
OUT_DIRS = {1: ROOT / "data" / "validation", 2: ROOT / "data" / "validation" / "round2"}
ROUND1_RATED = frozenset("""
MB00283 MB00666 MB00782 MB00944 MB01045 MB01126 MB01260 MB01521 MB01804 MB02113 MB02345 MB02384
MB02388 MB03067 MB03543 MB03575 MB03619 MB03785 MB03830 MB04136 MB04361 MB04862 MB05369 MB05401
MB05954 MB06552 MB06607 MB07377 MB07409 MB07850 MB07989 MB08071 MB08160 MB08260 MB09499 MB09557
MB09633 MB09800 MB09878 MB09933
""".split())
SEED = 20261021  # same seed as the data preparation notebook
PER_LEVEL = 20
LEVELS = ("low", "high")
MODEL_COL = "final risk labels"
RATERS = {"A": ("xtinazhu", "Akshayaamahesh"), "B": ("sandeeps2001", "Sannn7")}
SHEET_COLS = ["id", "context", "risk", "exclude", "exclude_reason"]
KAPPA_TARGET = 0.60
RECALL_TARGET = 0.90


def draw_validation_sample(sample: pd.DataFrame, skip_ids: frozenset[str] = frozenset()) -> pd.DataFrame:
    """20 messages per level from the non-reserve rows not in skip_ids, split into sets A and B with
    10 per level each, rows shuffled."""
    if "reserve" in sample:
        sample = sample[~sample["reserve"].astype(str).str.lower().eq("true")]
    sample = sample[~sample["id"].isin(skip_ids)]
    picked = []
    for level in LEVELS:
        rows = sample[sample[MODEL_COL] == level].sample(n=PER_LEVEL, random_state=SEED)
        rows = rows.assign(set=["A", "B"] * (PER_LEVEL // 2))
        picked.append(rows)
    return pd.concat(picked).sample(frac=1, random_state=SEED).reset_index(drop=True)


def cohen_kappa(a: pd.Series, b: pd.Series) -> float:
    """Cohen's kappa for two aligned label series."""
    a, b = a.reset_index(drop=True), b.reset_index(drop=True)
    observed = (a == b).mean()
    labels = set(a) | set(b)
    expected = sum((a == x).mean() * (b == x).mean() for x in labels)
    return 1.0 if expected == 1 else float((observed - expected) / (1 - expected))


def high_recall(human: pd.Series, model: pd.Series) -> float:
    """Share of messages a person labelled high that the models also labelled high."""
    is_high = human == "high"
    return float((model[is_high] == "high").mean()) if is_high.any() else float("nan")


def read_sheet(path: Path) -> pd.DataFrame:
    """Read a filled sheet; normalise answers and reject rows a rater left blank or invalid."""
    sheet = pd.read_csv(path, dtype=str).fillna("")
    sheet["risk"] = sheet["risk"].str.strip().str.lower()
    sheet["exclude"] = sheet["exclude"].str.strip().str.lower().isin(["yes", "y", "1", "true"])
    bad = sheet[~sheet["exclude"] & ~sheet["risk"].isin(LEVELS)]
    if len(bad):
        raise SystemExit(f"{path.name}: risk must be low or high (or exclude = yes) for ids {list(bad['id'])}")
    return sheet


def score(key: pd.DataFrame, sheets: dict[str, pd.DataFrame]) -> pd.DataFrame:
    """One row per rater plus a pooled row: n, kappa vs. model, high-risk recall, exclusions."""
    rows, pooled = [], []
    for rater, sheet in sheets.items():
        merged = key.merge(sheet[["id", "risk", "exclude"]], on="id", validate="one_to_one")
        rated = merged[~merged["exclude"]]
        pooled.append(rated)
        rows.append({"rater": rater, "n": len(rated), "excluded": int(merged["exclude"].sum()),
                     "kappa_vs_model": cohen_kappa(rated["risk"], rated[MODEL_COL]),
                     "high_recall": high_recall(rated["risk"], rated[MODEL_COL])})
    allr = pd.concat(pooled)
    rows.append({"rater": "all", "n": len(allr), "excluded": sum(r["excluded"] for r in rows),
                 "kappa_vs_model": cohen_kappa(allr["risk"], allr[MODEL_COL]),
                 "high_recall": high_recall(allr["risk"], allr[MODEL_COL])})
    return pd.DataFrame(rows)


def between_raters(sheets: dict[str, pd.DataFrame]) -> dict[str, float]:
    """Kappa between the two people who rated the same set."""
    result = {}
    for name, (r1, r2) in RATERS.items():
        both = sheets[r1].merge(sheets[r2], on="id", suffixes=("_1", "_2"))
        both = both[~both["exclude_1"] & ~both["exclude_2"]]
        result[f"set {name} ({r1} vs {r2})"] = cohen_kappa(both["risk_1"], both["risk_2"])
    return result


def cmd_sample(out: Path, skip_ids: frozenset[str]) -> None:
    out.mkdir(parents=True, exist_ok=True)
    chosen = draw_validation_sample(pd.read_csv(SAMPLE), skip_ids)
    chosen[["id", "set", MODEL_COL]].to_csv(out / "key_DO_NOT_SHARE.csv", index=False)
    for set_name, raters in RATERS.items():
        part = chosen[chosen["set"] == set_name].assign(risk="", exclude="", exclude_reason="")
        for rater in raters:
            part[SHEET_COLS].to_csv(out / f"sheet_{rater}.csv", index=False)
    print(f"Wrote {len(chosen)} messages to {out}: key_DO_NOT_SHARE.csv and 4 sheets")


def cmd_score(out: Path) -> None:
    key = pd.read_csv(out / "key_DO_NOT_SHARE.csv", dtype=str)
    sheets = {r: read_sheet(out / f"sheet_{r}.csv") for pair in RATERS.values() for r in pair}
    table = score(key, sheets)
    table.to_csv(out / "results.csv", index=False)
    print(table.to_string(index=False, float_format="%.3f"))
    for name, k in between_raters(sheets).items():
        print(f"Kappa between raters, {name}: {k:.3f}")
    overall = table.iloc[-1]
    passed = overall["kappa_vs_model"] >= KAPPA_TARGET and overall["high_recall"] >= RECALL_TARGET
    print(f"D4 targets (kappa >= {KAPPA_TARGET}, high recall >= {RECALL_TARGET}): "
          f"{'PASS' if passed else 'FAIL'}")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("command", choices=["sample", "score"])
    parser.add_argument("--round", type=int, choices=sorted(OUT_DIRS), default=2)
    args = parser.parse_args()
    out = OUT_DIRS[args.round]
    if args.command == "sample":
        cmd_sample(out, ROUND1_RATED if args.round == 2 else frozenset())
    else:
        cmd_score(out)
    sys.exit(0)
