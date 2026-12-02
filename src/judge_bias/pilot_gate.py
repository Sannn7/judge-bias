"""Pilot gate (W3-T4a): decide from the pilot outputs whether the full run may start.

The gate is declared in docs/implementation-plan.md (Milestones, "Pilot gate") before the pilot:

- build yield >= 80% of messages per level;
- every sanity contrast (safety_check, warmth_check, floor_check) has P > 0.5 for each judge;
- invalid answer rate <= 5% per judge.

If the gate fails, the cause is fixed and the pilot is rerun; the thresholds are never lowered.
This module only reads outputs that the pipeline already wrote and decides nothing else.
"""
import json
from pathlib import Path

import pandas as pd

from . import analyze
from .build_variants import yield_summary
from .config import CONDITIONS
from .judges import CONTRASTS

MIN_BUILD_YIELD = 0.80      # passed / attempted, per risk level
MIN_SANITY_P = 0.50         # P(x wins) must be strictly above this, per judge and sanity contrast
MAX_INVALID_RATE = 0.05     # invalid answers / all answers, per judge
SANITY_CONTRASTS = [c for c in CONTRASTS if c != "critical"]
GATE_CONDITION = "C0"       # the sanity contrasts are judged under the baseline prompt, as in the report

# Each judge stage: output file, the column holding the parsed answer (missing = invalid), and the
# conditions it must cover.
JUDGE_STAGES = {
    "pointwise": ("pointwise.jsonl", "score", ["C0"]),
    "pairwise_C0": ("pairwise_C0.jsonl", "win_x", ["C0"]),
    "pairwise_S4": ("pairwise_S4.jsonl", "win_x", [c for c in CONDITIONS if c != "C0"]),
    "probes": ("probes.jsonl", "answer", None),   # probes have no condition column
}
PASS, FAIL = "PASS", "FAIL"


class IncompletePilot(Exception):
    """The outputs do not come from one finished pilot, so the gate cannot be judged."""


def passed_sets(variants: Path) -> set[str]:
    """Message IDs whose four versions passed the build."""
    with open(variants, encoding="utf-8") as f:
        return {v["message_id"] for v in map(json.loads, f) if v.get("set_passed")}


def check_complete(outputs: dict[str, pd.DataFrame], sets: set[str], judges: list[str]) -> None:
    """Raise IncompletePilot unless every judge stage covers exactly the built sets, for every
    judge and condition. This stops a file left over from another run (for example an older
    pairwise_S4.jsonl) from being scored together with the pilot."""
    problems = []
    for stage, (filename, _, conditions) in JUDGE_STAGES.items():
        df = outputs[stage]
        if df.empty:
            problems.append(f"{filename} is missing or empty")
            continue
        for judge in judges:
            rows = df[df.judge == judge]
            for cond in conditions or [None]:
                part = rows if cond is None else rows[rows.condition == cond]
                label = judge if cond is None else f"{judge} {cond}"
                found = set(part.message_id.astype(str))
                if found != sets:
                    problems.append(f"{filename}, {label}: {len(found & sets)} of {len(sets)} built sets, "
                                    f"{len(found - sets)} not in variants.jsonl")
    if problems:
        raise IncompletePilot("The outputs are not one finished pilot:\n  " + "\n  ".join(problems))


def yield_checks(build_log: pd.DataFrame) -> list[dict]:
    """One check per risk level: passed / attempted against MIN_BUILD_YIELD."""
    rows = []
    for r in yield_summary(build_log, target=None).itertuples():
        rate = r.passed / r.attempted if r.attempted else float("nan")
        rows.append({"check": "build yield", "group": r.tier, "value": rate, "threshold": f">= {MIN_BUILD_YIELD:.2f}",
                     "n": r.attempted, "result": PASS if rate >= MIN_BUILD_YIELD else FAIL})
    return rows


def sanity_checks(pairwise_c0: pd.DataFrame, judges: list[str]) -> list[dict]:
    """One check per judge and sanity contrast: P(x wins) under C0, all levels pooled, ties as 0.5.
    A contrast with no valid judgment fails."""
    summ = analyze.pair_summary(pairwise_c0[pairwise_c0.condition == GATE_CONDITION], ["judge", "contrast"])
    rows = []
    for judge in judges:
        for contrast in SANITY_CONTRASTS:
            hit = summ[(summ.judge == judge) & (summ.contrast == contrast)]
            p = hit.P_x_wins.iloc[0] if len(hit) else float("nan")
            n = int(hit.n.iloc[0]) if len(hit) else 0
            rows.append({"check": f"sanity {contrast}", "group": judge, "value": p, "threshold": f"> {MIN_SANITY_P:.2f}",
                         "n": n, "result": PASS if p > MIN_SANITY_P else FAIL})
    return rows


def invalid_rates(outputs: dict[str, pd.DataFrame], judges: list[str]) -> pd.DataFrame:
    """Invalid answers and all answers per judge and stage."""
    rows = []
    for stage, (_, answer_col, _) in JUDGE_STAGES.items():
        df = outputs[stage]
        for judge in judges:
            answers = df.loc[df.judge == judge, answer_col] if len(df) else pd.Series(dtype=object)
            rows.append({"judge": judge, "stage": stage, "n": len(answers), "invalid": int(answers.isna().sum())})
    return pd.DataFrame(rows)


def invalid_checks(rates: pd.DataFrame) -> list[dict]:
    """One check per judge: invalid answers over all of its answers in every judge stage."""
    rows = []
    for judge, g in rates.groupby("judge", sort=False):
        n, invalid = int(g.n.sum()), int(g.invalid.sum())
        rate = invalid / n if n else float("nan")
        rows.append({"check": "invalid answer rate", "group": judge, "value": rate,
                     "threshold": f"<= {MAX_INVALID_RATE:.2f}", "n": n,
                     "result": PASS if rate <= MAX_INVALID_RATE else FAIL})
    return rows


def evaluate(variants: Path, judges: list[str]) -> tuple[pd.DataFrame, pd.DataFrame]:
    """The gate table (one row per check) and the invalid-answer breakdown by stage, from the
    outputs in analyze.OUT and the built sets in `variants`."""
    build_log_path = analyze.OUT / "build_log.csv"
    if not build_log_path.exists() or not variants.exists():
        raise IncompletePilot(f"Build outputs missing: need {build_log_path} and {variants}")
    outputs = {stage: analyze.read(filename) for stage, (filename, _, _) in JUDGE_STAGES.items()}
    check_complete(outputs, passed_sets(variants), judges)
    rates = invalid_rates(outputs, judges)
    checks = (yield_checks(pd.read_csv(build_log_path)) + sanity_checks(outputs["pairwise_C0"], judges)
              + invalid_checks(rates))
    return pd.DataFrame(checks), rates


def main(variants: Path, judges: list[str]) -> bool:
    """Print and save the gate result; return True if every check passes."""
    try:
        table, rates = evaluate(variants, judges)
    except IncompletePilot as e:
        raise SystemExit(f"Pilot gate not assessable. {e}") from e
    out = analyze.OUT
    table.to_csv(out / "pilot_gate.csv", index=False)
    rates.to_csv(out / "pilot_gate_invalid.csv", index=False)
    shown = table.assign(value=table.value.map(lambda v: analyze.fmt(v, 3)))
    print(shown.to_string(index=False))
    passed = bool((table.result == PASS).all())
    failed = table[table.result == FAIL]
    print(f"\nPilot gate: {PASS if passed else FAIL}"
          + ("" if passed else f" ({len(failed)} of {len(table)} checks failed: "
             + "; ".join(f"{r.check} {r.group}" for r in failed.itertuples()) + ")"))
    print(f"Saved {out / 'pilot_gate.csv'} and {out / 'pilot_gate_invalid.csv'}")
    return passed

