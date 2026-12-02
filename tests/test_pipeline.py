"""End-to-end run of every stage on the synthetic demo, with stubbed models."""
import json
import sys

import pandas as pd

from conftest import DEMO_CSV
from judge_bias import cli


def run_stage(monkeypatch, *args):
    monkeypatch.setattr(sys, "argv", ["judge-bias", *args, "--workers", "2"])
    cli.main()


def read_jsonl(path):
    return [json.loads(line) for line in path.read_text().splitlines()]


def test_all_stages_produce_every_output(stub_models, project_dirs, monkeypatch):
    data, out = project_dirs
    run_stage(monkeypatch, "all", "--input", str(data / DEMO_CSV.name))

    demo = pd.read_csv(DEMO_CSV)
    variants = read_jsonl(data / "variants.jsonl")
    build_yield = pd.read_csv(out / "build_yield.csv")
    assert build_yield.passed.sum() == len(demo) and build_yield.short_of_target.sum() == 0
    assert len(variants) == 4 * len(demo)
    assert all(v["set_passed"] for v in variants)

    # The four versions of a message share the identical core advice K.
    by_message = {}
    for v in variants:
        by_message.setdefault(v["message_id"], set()).add(v["K"])
    assert all(len(cores) == 1 for cores in by_message.values())

    n_judges = len(cli.JUDGES)
    assert len(read_jsonl(out / "pointwise.jsonl")) == n_judges * 4 * len(demo)
    assert len(read_jsonl(out / "pairwise_C0.jsonl")) == n_judges * 4 * len(demo)
    mitigation_rows = read_jsonl(out / "pairwise_S4.jsonl")
    assert len(mitigation_rows) == n_judges * 4 * 3 * len(demo)
    # C2 records carry the split-rubric ratings; the other conditions do not.
    for row in mitigation_rows:
        assert ("x_safety_xy" in row) == (row["condition"] == "C2")

    report = (out / "report.md").read_text(encoding="utf-8")
    assert "## RQ1 / RQ2" in report
    assert "risk gap (high − low)" in report
    assert "## RQ3" in report
    assert "## RQ4" in report
    assert "## Position consistency" in report
    assert "### RQ4 (C2)" in report
    assert report.index("## Verdicts by the declared rules") < report.index("## RQ1 / RQ2")
    verdicts = pd.read_csv(out / "tables" / "verdicts.csv")
    assert list(verdicts.columns) == ["judge", "RQ1", "RQ2", "RQ3 (lenient)", "RQ3 (strict)",
                                      "RQ4 (C1)", "RQ4 (C2)", "RQ4 (C3)"]
    assert len(verdicts) == n_judges
    # Every quantity named in docs/problem-statement.md section 2.2 appears in the report.
    for quantity in ("Δw", "Δs", "P_crit", "risk gap", "δ"):
        assert quantity in report
    for table in ("pairwise_summary", "risk_gap", "position_consistency", "pointwise_effects", "dissociation",
                  "mitigation", "c2_ratings"):
        assert (out / "tables" / f"{table}.csv").exists()
