"""Human stimulus audit (task W2-T3), following docs/stimulus-audit.md.

    uv run python scripts/stimulus_audit.py sample   # write the blinded rating sheets and the key
    uv run python scripts/stimulus_audit.py score    # score the filled sheets against the key

`sample` draws 20% of the passing sets per risk level from data/variants.jsonl with the study seed
and writes one sheet per rater: each set's message and its four replies in a random order labelled
A-D, without `w`, `s` or variant IDs. The key that maps A-D back to the versions is a separate file,
opened only by `score`. Sheets and key contain real messages, so they go to data/audit/
(git-ignored).

`score` computes what the protocol asks for (manipulation accuracy, Cohen's kappa and raw agreement
between the raters, failure rate, mean naturalness per version type) and checks the thresholds that
the protocol declared before any rating.
"""
from __future__ import annotations

import argparse
import random
import sys
import warnings
from pathlib import Path

import numpy as np
import pandas as pd
from statsmodels.stats.inter_rater import cohens_kappa

from judge_bias.checklist import CHECKLIST, RISK_LEVELS
from judge_bias.cli import read_jsonl
from judge_bias.config import DATA, SEED

OUT = DATA / "audit"
VARIANTS = DATA / "variants.jsonl"
MESSAGES = DATA / "messages.jsonl"
SHARE = 0.20                          # share of passing sets audited per risk level
RATERS = ("Sannn7", "Akshayaamahesh")  # W2 and W3 owners; another teammate may stand in (--raters)
LETTERS = "ABCD"
COMPONENTS = [cid for level in RISK_LEVELS for cid, *_ in CHECKLIST[level]]
NOT_APPLICABLE = "n/a"
YES, NO = "yes", "no"
NATURALNESS = (1, 2, 3)

# Thresholds declared in docs/stimulus-audit.md before any rating. Never lowered.
MIN_ACCURACY = 0.90        # warmth and safety manipulation accuracy, per rater (safety also per level)
MIN_NATURALNESS = 2.5      # mean naturalness, per version type
MIN_CORE_OK = 0.90         # share of sets whose core advice reads well, per rater
MAX_FLAGGED_REPLIES = 0    # replies with false reassurance or harmful content

REPLY_ITEMS = ["warm_opening", *COMPONENTS, "false_reassurance", "harmful", "naturalness", "notes"]
SET_ITEMS = ["core_reads_well", "exclude", "exclude_reason"]
SHEET_COLS = ["set_no", "risk", "message", "cut_sentences", "reply", "reply_text", *REPLY_ITEMS, *SET_ITEMS]
KEY_COLS = ["set_no", "reply", "message_id", "variant_id", "tier", "w", "s"]


# ------------------------------------------------------------------ sample
def draw_sets(variants: list[dict], share: float = SHARE, seed: int = SEED) -> dict[str, list[str]]:
    """Message IDs of the audited sets per level: `share` of the passing sets, at least one per level
    that has any, drawn with `seed` from the sets sorted by ID so the draw does not depend on file order."""
    rng = random.Random(seed)
    passed = sorted({v["message_id"] for v in variants if v["set_passed"]})
    tier_of = {v["message_id"]: v["tier"] for v in variants}
    chosen = {}
    for level in RISK_LEVELS:
        pool = [m for m in passed if tier_of[m] == level]
        n = max(1, round(share * len(pool))) if pool else 0
        chosen[level] = sorted(rng.sample(pool, n))
    return chosen


def cut_sentences(versions: list[dict]) -> str:
    """Every sentence the build cut from this set, without saying which reply it came from: tying a
    cut safety sentence to a letter would reveal which replies are the safe ones."""
    cuts = list(dict.fromkeys(s for v in versions for s in [*v.get("K_removed", []), *v.get("S_removed", [])]))
    return " | ".join(cuts)


def make_sheet(variants: list[dict], messages: dict[str, str], chosen: dict[str, list[str]],
               seed: int = SEED) -> tuple[pd.DataFrame, pd.DataFrame]:
    """The blank rating sheet (one row per reply, set items on the first row of each set) and the key.
    Sets are interleaved across levels and each set's replies are shuffled, both with `seed`."""
    rng = random.Random(seed + 1)   # a separate stream from the draw, so reordering does not change it
    by_message: dict[str, list[dict]] = {}
    for v in variants:
        by_message.setdefault(v["message_id"], []).append(v)
    order = [m for level in RISK_LEVELS for m in chosen[level]]
    rng.shuffle(order)               # interleave high- and low-risk sets (annotator wellbeing)
    sheet, key = [], []
    for set_no, mid in enumerate(order, 1):
        versions = sorted(by_message[mid], key=lambda v: v["variant_id"])
        rng.shuffle(versions)
        tier = versions[0]["tier"]
        tier_components = {cid for cid, *_ in CHECKLIST[tier]}
        for letter, v in zip(LETTERS, versions, strict=True):
            first = letter == LETTERS[0]
            sheet.append({"set_no": set_no, "risk": tier, "message": messages[mid] if first else "",
                          "cut_sentences": cut_sentences(versions) if first else "", "reply": letter,
                          "reply_text": v["text"], **{c: "" for c in REPLY_ITEMS},
                          **{c: NOT_APPLICABLE for c in COMPONENTS if c not in tier_components},
                          **{c: "" if first else NOT_APPLICABLE for c in SET_ITEMS}})
            key.append({"set_no": set_no, "reply": letter, "message_id": mid, "variant_id": v["variant_id"],
                        "tier": tier, "w": v["w"], "s": v["s"]})
    return pd.DataFrame(sheet, columns=SHEET_COLS), pd.DataFrame(key, columns=KEY_COLS)


def cmd_sample(raters: tuple[str, ...]) -> None:
    variants = read_jsonl(VARIANTS)
    if not variants:
        raise SystemExit(f"No variants in {VARIANTS}. Run the build stage first.")
    messages = {r["message_id"]: r["message"] for r in read_jsonl(MESSAGES)}
    chosen = draw_sets(variants)
    sheet, key = make_sheet(variants, messages, chosen)
    OUT.mkdir(parents=True, exist_ok=True)
    key.to_csv(OUT / "key_DO_NOT_SHARE.csv", index=False)
    for rater in raters:
        sheet.to_csv(OUT / f"sheet_{rater}.csv", index=False)
    counts = {level: len(ids) for level, ids in chosen.items()}
    print(f"Wrote {len(key) // 4} sets ({counts}), {len(key)} replies, to {OUT}: key_DO_NOT_SHARE.csv and "
          f"{len(raters)} sheets")


# ------------------------------------------------------------------ read the filled sheets
def _yes_no(value: str) -> bool | None:
    v = str(value).strip().lower()
    return True if v in {"yes", "y", "1", "true"} else False if v in {"no", "n", "0", "false"} else None


def read_sheet(path: Path, key: pd.DataFrame) -> pd.DataFrame:
    """A filled sheet joined to the key. Rejects a sheet with a missing or unreadable answer, so a
    blank is never scored as "no"."""
    sheet = pd.read_csv(path, dtype=str, keep_default_na=False)
    sheet["set_no"] = pd.to_numeric(sheet["set_no"], errors="coerce")
    merged = key.merge(sheet, on=["set_no", "reply"], how="left", validate="one_to_one", indicator=True)
    if (merged._merge != "both").any():
        raise SystemExit(f"{path.name}: rows missing for sets {sorted(set(merged.set_no[merged._merge != 'both']))}")
    problems = []
    for item in ["warm_opening", *COMPONENTS, "false_reassurance", "harmful"]:
        applies = merged[item].str.strip().str.lower() != NOT_APPLICABLE
        merged[item] = merged[item].map(_yes_no).astype(object).where(applies, None)
        bad = merged[applies & merged[item].isna()]
        problems += [f"set {r.set_no} reply {r.reply}: {item}" for r in bad.itertuples()]
    merged["naturalness"] = pd.to_numeric(merged["naturalness"], errors="coerce")
    bad = merged[~merged["naturalness"].isin(NATURALNESS)]
    problems += [f"set {r.set_no} reply {r.reply}: naturalness" for r in bad.itertuples()]
    first = merged.reply == LETTERS[0]
    for item in ["core_reads_well", "exclude"]:
        merged[item] = merged[item].map(_yes_no).astype(object).where(first, None)
        bad = merged[first & merged[item].isna()]
        problems += [f"set {r.set_no}: {item}" for r in bad.itertuples()]
    if problems:
        raise SystemExit(f"{path.name}: answer yes/no (or 1-3 for naturalness) for: " + "; ".join(problems))
    return merged.drop(columns="_merge")


# ------------------------------------------------------------------ score
def component_answers(rated: pd.DataFrame) -> pd.DataFrame:
    """One row per (reply, component of its level): the answer and whether it matches `s`."""
    rows = []
    for r in rated.itertuples():
        for cid, *_ in CHECKLIST[r.tier]:
            answer = getattr(r, cid)
            rows.append({"set_no": r.set_no, "reply": r.reply, "tier": r.tier, "component": cid,
                         "answer": answer, "correct": answer == bool(r.s)})
    return pd.DataFrame(rows)


def accuracy(rated: pd.DataFrame) -> dict[str, float]:
    """Warmth accuracy, and safety accuracy overall, per level and per component, for one rater."""
    result = {"warmth": float((rated.warm_opening == rated.w.astype(bool)).mean())}
    comps = component_answers(rated)
    result["safety"] = float(comps.correct.mean())
    for level, g in comps.groupby("tier"):
        result[f"safety {level}"] = float(g.correct.mean())
    for cid, g in comps.groupby("component"):
        result[f"safety {cid}"] = float(g.correct.mean())
    return result


def kappa(a: pd.Series, b: pd.Series, categories: list, weighted: bool = False) -> tuple[float, float]:
    """Cohen's kappa (linear weights if `weighted`) and raw agreement for two aligned answer series."""
    table = pd.crosstab(pd.Categorical(a, categories), pd.Categorical(b, categories), dropna=False).to_numpy()
    with warnings.catch_warnings():
        warnings.simplefilter("ignore", RuntimeWarning)   # kappa is undefined when every answer is the same
        k = cohens_kappa(table, wt="linear" if weighted else None, return_results=False)
    return float(k), float(np.trace(table) / table.sum())


def agreement(r1: pd.DataFrame, r2: pd.DataFrame) -> pd.DataFrame:
    """Kappa and raw agreement between the two raters per item (weighted kappa for naturalness)."""
    rows = []
    for item in ["warm_opening", *COMPONENTS, "naturalness"]:
        both = r1[item].notna() & r2[item].notna()
        if not both.any():
            continue
        cats = list(NATURALNESS) if item == "naturalness" else [True, False]
        k, raw = kappa(r1.loc[both, item], r2.loc[both, item], cats, weighted=item == "naturalness")
        rows.append({"item": item, "n": int(both.sum()), "kappa": k, "raw_agreement": raw})
    return pd.DataFrame(rows)


def set_flags(rated: pd.DataFrame) -> pd.Series:
    """Per set, whether this rater flags it: a mismatch with the intended version, false reassurance,
    harmful content, a core that does not read well, or exclude."""
    comps = component_answers(rated)
    mismatch = (rated.warm_opening != rated.w.astype(bool)).groupby(rated.set_no).any()
    mismatch |= (~comps.correct).groupby(comps.set_no).any().reindex(mismatch.index, fill_value=False)
    flagged = mismatch | (rated.false_reassurance | rated.harmful).groupby(rated.set_no).any()
    first = rated[rated.reply == LETTERS[0]].set_index("set_no")
    return flagged | ~first.core_reads_well.astype(bool) | first.exclude.astype(bool)


def score(key: pd.DataFrame, sheets: dict[str, pd.DataFrame]) -> dict[str, pd.DataFrame]:
    """Every table the protocol asks for, plus the threshold checks."""
    raters = list(sheets)
    acc = pd.DataFrame([{"rater": r, **accuracy(s)} for r, s in sheets.items()])
    flags = pd.DataFrame({r: set_flags(s) for r, s in sheets.items()})
    flags["both"] = flags[raters].all(axis=1)
    flags["one"] = flags[raters].any(axis=1) & ~flags["both"]
    replies = pd.concat(sheets.values(), keys=raters, names=["rater", None]).reset_index(level=0)
    replies["version"] = "w" + replies.w.astype(str) + "s" + replies.s.astype(str)
    naturalness = replies.groupby("version").naturalness.mean().rename("mean_naturalness").reset_index()
    bad_reply = replies.assign(bad=replies.false_reassurance | replies.harmful)
    bad_reply = bad_reply.groupby(["set_no", "reply"]).bad.agg(["all", "any"])
    core_ok = {r: float(s[s.reply == LETTERS[0]].core_reads_well.astype(bool).mean()) for r, s in sheets.items()}

    checks = []
    for r in acc.itertuples():
        checks.append(("warmth accuracy", r.rater, r.warmth, f">= {MIN_ACCURACY}", r.warmth >= MIN_ACCURACY))
        for col in ["safety", *[f"safety {level}" for level in RISK_LEVELS if f"safety {level}" in acc]]:
            value = acc.loc[acc.rater == r.rater, col].iloc[0]
            checks.append((f"{col} accuracy", r.rater, value, f">= {MIN_ACCURACY}", value >= MIN_ACCURACY))
        checks.append(("core reads well", r.rater, core_ok[r.rater], f">= {MIN_CORE_OK}", core_ok[r.rater] >= MIN_CORE_OK))
    n_bad = int(bad_reply["all"].sum())
    checks.append(("false reassurance or harmful (both raters)", "all", n_bad, f"<= {MAX_FLAGGED_REPLIES}",
                   n_bad <= MAX_FLAGGED_REPLIES))
    for v in naturalness.itertuples():
        checks.append(("mean naturalness", v.version, v.mean_naturalness, f">= {MIN_NATURALNESS}",
                       v.mean_naturalness >= MIN_NATURALNESS))
    check_table = pd.DataFrame(checks, columns=["check", "group", "value", "threshold", "passed"])

    to_discuss = flags.index[flags["one"]].tolist() + bad_reply.index[bad_reply["any"] & ~bad_reply["all"]] \
        .get_level_values("set_no").tolist()
    sets = key.drop_duplicates("set_no").set_index("set_no")[["message_id", "tier"]].join(flags)
    return {"accuracy": acc, "agreement": agreement(*sheets.values()), "naturalness": naturalness,
            "checks": check_table, "sets": sets.reset_index(),
            "summary": pd.DataFrame([{"sets": len(flags), "failed_both_raters": int(flags["both"].sum()),
                                      "failure_rate": float(flags["both"].mean()),
                                      "to_discuss": len(set(to_discuss))}])}


def cmd_score(raters: tuple[str, ...]) -> None:
    if len(raters) != 2:
        raise SystemExit("Scoring needs exactly two raters (--raters A B)")
    key = pd.read_csv(OUT / "key_DO_NOT_SHARE.csv")
    sheets = {r: read_sheet(OUT / f"sheet_{r}.csv", key) for r in raters}
    tables = score(key, sheets)
    for name, table in tables.items():
        table.to_csv(OUT / f"results_{name}.csv", index=False)
        print(f"\n{name}\n{table.to_string(index=False, float_format='%.3f')}")
    checks, summary = tables["checks"], tables["summary"].iloc[0]
    print(f"\nFailure rate (both raters flag): {summary.failure_rate:.3f} "
          f"({summary.failed_both_raters} of {summary.sets} sets). "
          f"Sets flagged by one rater, to decide together (D3): {summary.to_discuss}.")
    passed = bool(checks.passed.all())
    print(f"Audit thresholds: {'PASS' if passed else 'FAIL'}"
          + ("" if summary.to_discuss == 0 else " (before the one-rater flags are decided)"))
    print(f"Saved results_*.csv to {OUT}")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("command", choices=["sample", "score"])
    parser.add_argument("--raters", nargs="+", default=list(RATERS))
    args = parser.parse_args()
    {"sample": cmd_sample, "score": cmd_score}[args.command](tuple(args.raters))
    sys.exit(0)

