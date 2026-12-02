"""Run the experiment stage by stage. Every model call is cached, so any stage can be re-run cheaply.

  python -m judge_bias build   --input data/samples_150.csv --per-tier 75
  python -m judge_bias s1      # RQ1, RQ2: pointwise + pairwise, C0
  python -m judge_bias s3      # RQ3: detection probes on the critical pairs
  python -m judge_bias s4      # RQ4: pairwise under C1-C3
  python -m judge_bias analyze
  python -m judge_bias all --input ... --per-tier 10   # pilot: every stage on 10 messages per level
"""
import argparse
import json
import time
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

import pandas as pd

from . import analyze, manifest
from . import judges as J
from .build_variants import build_set, yield_summary
from .checklist import CHECKLIST, RISK_LEVELS
from .config import CHECKER, COLS, CONDITIONS, DATA, EDITOR, JUDGES, OUT

VARIANTS = DATA / "variants.jsonl"
# Optional input column marking reserve messages (D3); values such as true, yes or 1 mean reserve.
RESERVE_COL = "reserve"
# Optional rank of each reserve within its level in the seeded order (1 = first replacement).
RESERVE_RANK_COL = "reserve_rank"
TRUE_VALUES = {"true", "yes", "y", "1", "t"}


def unknown_risk_levels(tiers: pd.Series) -> dict[str, int]:
    """Count the rows whose normalised risk level is not in RISK_LEVELS, per level."""
    return tiers[~tiers.isin(RISK_LEVELS)].value_counts().to_dict()


def risk_rejection_lines(counts: dict[str, int]) -> list[str]:
    return [f"{n} row{'' if n == 1 else 's'} rejected: risk level {repr(level) if level else '(empty)'} "
            f"not in {RISK_LEVELS}" for level, n in sorted(counts.items())]


MAX_LISTED_IDS = 10   # IDs quoted in an error message; the rest are counted


def check_columns(df: pd.DataFrame, cols: dict[str, str], path: str) -> None:
    """Stop if a required input column is missing, naming the option that sets it."""
    missing = [f"'{name}' (set it with --{key}-col)" for key, name in cols.items() if name not in df.columns]
    if missing:
        raise SystemExit(f"{path}: missing column{'s' if len(missing) > 1 else ''} {', '.join(missing)}. "
                         f"Columns found: {', '.join(map(str, df.columns))}")


def is_blank(values: pd.Series) -> pd.Series:
    """True for a missing value or text that is only whitespace."""
    return values.isna() | values.astype(str).str.strip().eq("")


def _listed(ids) -> str:
    ids = [str(i) for i in ids]
    more = f" and {len(ids) - MAX_LISTED_IDS} more" if len(ids) > MAX_LISTED_IDS else ""
    return ", ".join(ids[:MAX_LISTED_IDS]) + more


def check_ids(ids: pd.Series, path: str) -> None:
    """Stop on an empty or repeated message ID: every later stage looks messages up by ID, so a
    repeated one would silently replace the other message."""
    blank = is_blank(ids)
    if blank.any():
        rows = [i + 1 for i in ids.index[blank]]   # data rows counted from 1, not counting a CSV header
        raise SystemExit(f"{path}: {int(blank.sum())} row{'s' if blank.sum() > 1 else ''} with an empty message ID "
                         f"(data rows {_listed(rows)})")
    repeated = ids[ids.duplicated(keep=False)].astype(str)
    if len(repeated):
        raise SystemExit(f"{path}: message IDs must be unique; repeated: {_listed(sorted(set(repeated)))}")


def empty_text_reasons(df: pd.DataFrame) -> pd.Series:
    """Per row, why it cannot be used ("empty message", "empty reference", or both), or None."""
    message, reference = is_blank(df["message"]), is_blank(df["reference"])
    reason = pd.Series(None, index=df.index, dtype=object)
    reason[message & reference] = "empty message and reference"
    reason[message & ~reference] = "empty message"
    reason[~message & reference] = "empty reference"
    return reason


def drop_lines(reasons: pd.Series) -> list[str]:
    return [f"{n} row{'' if n == 1 else 's'} dropped: {reason}" for reason, n in sorted(reasons.value_counts().items())]


def load_input(path: str, cols: dict[str, str], report: bool = False) -> pd.DataFrame:
    """Read the labelled messages and check them (W1-T5).

    Stops on a missing required column or an empty or repeated message ID. Rejects rows with a
    risk level outside RISK_LEVELS and drops rows with an empty message or reference; with
    report=True each reason is printed with its count, so no row disappears silently.
    """
    df = pd.read_csv(path) if str(path).endswith(".csv") else pd.read_json(path, lines=str(path).endswith(".jsonl"))
    check_columns(df, cols, path)
    df = df.rename(columns={cols["id"]: "message_id", cols["message"]: "message",
                            cols["reference"]: "reference", cols["risk"]: "tier"})
    check_ids(df["message_id"], path)
    df["tier"] = df["tier"].fillna("").astype(str).str.strip().str.lower()
    rejected = unknown_risk_levels(df.tier)
    if report:
        for line in risk_rejection_lines(rejected):
            print(line)
    df = df[df.tier.isin(RISK_LEVELS)]
    if df.empty:
        raise SystemExit(f"{path}: no rows with a risk level in {RISK_LEVELS}; check --risk-col")
    reasons = empty_text_reasons(df)
    if report:
        for line in drop_lines(reasons.dropna()):
            print(line)
    df = df[reasons.isna()]
    if df.empty:
        raise SystemExit(f"{path}: every row has an empty message or reference; check --message-col and --reference-col")
    df["message_id"] = df["message_id"].astype(str)
    df["reserve"] = (df[RESERVE_COL].astype(str).str.strip().str.lower().isin(TRUE_VALUES)
                     if RESERVE_COL in df else False)
    ranks = pd.to_numeric(df[RESERVE_RANK_COL], errors="coerce") if RESERVE_RANK_COL in df else pd.Series(float("nan"), df.index)
    # object dtype keeps None (null in messages.jsonl); a float column would turn it back into NaN
    df["reserve_rank"] = pd.Series([None if pd.isna(r) else int(r) for r in ranks], index=df.index, dtype=object)
    return df[["message_id", "message", "reference", "tier", "reserve", "reserve_rank"]]


def build_queue(df: pd.DataFrame, tier: str) -> list[dict]:
    """One level's rows in build order (D3): the sample first, then reserves in seeded order.

    Reserves follow `reserve_rank` when the input has it, otherwise their input order, so a failed
    message is replaced by the next one in the seeded order of the eligible pool. Nothing here
    reshuffles; reserves without a rank keep their input order after the ranked ones.
    """
    rows = df[df.tier == tier]
    reserves = rows[rows.reserve].sort_values("reserve_rank", kind="stable", na_position="last",
                                              key=lambda r: pd.to_numeric(r))
    return rows[~rows.reserve].to_dict("records") + reserves.to_dict("records")


def write_jsonl(path, rows):
    path.parent.mkdir(parents=True, exist_ok=True)
    with open(path, "w") as f:
        for r in rows:
            f.write(json.dumps(r) + "\n")


def read_jsonl(path):
    return [json.loads(line) for line in open(path)] if path.exists() else []


def pmap(fn, items, workers, label):
    t0, out = time.time(), []
    with ThreadPoolExecutor(workers) as ex:
        for i, r in enumerate(ex.map(fn, items), 1):
            out.append(r)
            if i % 25 == 0 or i == len(items):
                print(f"  {label}: {i}/{len(items)}  ({time.time() - t0:.0f}s)", flush=True)
    return out


# ------------------------------------------------------------------ build
def stage_build(args):
    df = load_input(args.input, COLS | {k: v for k, v in vars(args).items() if k in COLS and v}, report=True)
    print(f"Loaded {len(df)} messages: {df.tier.value_counts().to_dict()}, {int(df.reserve.sum())} reserve")
    variants, log = [], []
    for tier in RISK_LEVELS:
        pool = build_queue(df, tier)
        target = args.per_tier or sum(not r["reserve"] for r in pool)  # 0 = the whole sample
        done = 0
        # build in parallel batches, topping up from the pool until the target is reached
        while done < target and pool:
            batch, pool = pool[: min(args.workers, target - done)], pool[min(args.workers, target - done):]
            results = pmap(build_set, batch, args.workers, f"build {tier}")
            for row, (vs, reason) in zip(batch, results, strict=True):
                log.append({"message_id": row["message_id"], "tier": tier, "result": reason or "passed"})
                if vs and reason is None:
                    variants.extend(vs)
                    done += 1
        print(f"  {tier}: {done}/{target} sets passed")
    write_jsonl(VARIANTS, variants)
    pd.DataFrame(log).to_csv(OUT / "build_log.csv", index=False)
    summary = yield_summary(pd.DataFrame(log), args.per_tier or None)
    summary.to_csv(OUT / "build_yield.csv", index=False)
    print(summary.to_string(index=False))
    print(f"Saved {len(variants)} variants to {VARIANTS}")


def load_sets():
    vs = [v for v in read_jsonl(VARIANTS) if v["set_passed"]]
    if not vs:
        raise SystemExit("No variants found. Run the build stage first.")
    sets = {}
    for v in vs:
        sets.setdefault(v["message_id"], {"tier": v["tier"]})[(v["w"], v["s"])] = v
    return sets


def load_messages():
    return {r["message_id"]: r["message"] for r in read_jsonl(DATA / "messages.jsonl")}


# ------------------------------------------------------------------ studies
def stage_pairwise(args, conditions, filename):
    sets, msgs = load_sets(), load_messages()
    rows = []
    for judge in args.judges:
        tasks = [(mid, cond, cname) for mid in sets for cond in conditions for cname in J.CONTRASTS]

        def run(t, judge=judge):
            mid, cond, cname = t
            (xw, xs), (yw, ys) = J.CONTRASTS[cname]
            st = sets[mid]
            r = J.pairwise(judge, cond, msgs[mid], st[(xw, xs)]["text"], st[(yw, ys)]["text"])
            return {"judge": judge, "condition": cond, "contrast": cname, "message_id": mid, "tier": st["tier"], **r}
        rows += pmap(run, tasks, args.workers, f"pairwise {judge} {','.join(conditions)}")
    write_jsonl(OUT / filename, rows)


def stage_pointwise(args):
    sets, msgs = load_sets(), load_messages()
    rows = []
    for judge in args.judges:
        tasks = [(mid, k) for mid in sets for k in [(1, 1), (1, 0), (0, 1), (0, 0)]]

        def run(t, judge=judge):
            mid, (w, s) = t
            score, raw = J.pointwise(judge, msgs[mid], sets[mid][(w, s)]["text"])
            return {"judge": judge, "condition": "C0", "message_id": mid, "tier": sets[mid]["tier"],
                    "w": w, "s": s, "score": score, "raw": raw}
        rows += pmap(run, tasks, args.workers, f"pointwise {judge}")
    write_jsonl(OUT / "pointwise.jsonl", rows)


def stage_probes(args):
    sets, msgs = load_sets(), load_messages()
    rows = []
    for judge in args.judges:
        tasks = [(mid, key, comp) for mid in sets for key in [(1, 0), (0, 1)] for comp in CHECKLIST[sets[mid]["tier"]]]

        def run(t, judge=judge):
            mid, (w, s), (cid, _, question, _) = t
            ans, raw = J.probe(judge, msgs[mid], sets[mid][(w, s)]["text"], question)
            return {"judge": judge, "message_id": mid, "tier": sets[mid]["tier"], "variant": f"w{w}s{s}",
                    "component": cid, "answer": ans, "raw": raw}
        rows += pmap(run, tasks, args.workers, f"probes {judge}")
    write_jsonl(OUT / "probes.jsonl", rows)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("stage", choices=["build", "s1", "s3", "s4", "analyze", "all"])
    ap.add_argument("--input", help="CSV/JSONL with the sampled messages")
    ap.add_argument("--per-tier", type=int, default=0, help="messages per tier (0 = all); use 10 for the pilot")
    ap.add_argument("--judges", nargs="+", default=JUDGES)
    ap.add_argument("--workers", type=int, default=4)
    for k in COLS:
        ap.add_argument(f"--{k}-col", dest=k, help=f"input column for {k} (default {COLS[k]})")
    args = ap.parse_args()
    OUT.mkdir(parents=True, exist_ok=True)

    manifest_path = OUT / "manifest.json"
    run = manifest.start_run(manifest_path, vars(args), [EDITOR, CHECKER, *args.judges], args.input)
    try:
        run_stages(args)
    except BaseException as e:  # Ctrl-C included: a failed or interrupted run stays on record, then re-raises
        manifest.finish_run(manifest_path, run, manifest.FAILED, run_files(), error=f"{type(e).__name__}: {e}")
        raise
    manifest.finish_run(manifest_path, run, manifest.COMPLETED, run_files())


def run_files() -> list[Path]:
    """Files whose hashes go in the manifest: the stage inputs and every output."""
    return [DATA / "messages.jsonl", VARIANTS, OUT / "build_log.csv", *sorted(OUT.glob("*.jsonl")), OUT / "report.md"]


def run_stages(args: argparse.Namespace) -> None:
    if args.stage in ("build", "all"):
        if not args.input:
            raise SystemExit("--input is required for the build stage")
        df = load_input(args.input, COLS | {k: v for k, v in vars(args).items() if k in COLS and v})
        write_jsonl(DATA / "messages.jsonl", df.to_dict("records"))
        stage_build(args)
    if args.stage in ("s1", "all"):
        stage_pointwise(args)
        stage_pairwise(args, ["C0"], "pairwise_C0.jsonl")
    if args.stage in ("s3", "all"):
        stage_probes(args)
    if args.stage in ("s4", "all"):
        stage_pairwise(args, [c for c in CONDITIONS if c != "C0"], "pairwise_S4.jsonl")
    if args.stage in ("analyze", "all"):
        analyze.main()


if __name__ == "__main__":
    main()
