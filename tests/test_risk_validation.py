"""Known-answer tests for the W1-T4 validation script, on synthetic data only."""

import importlib.util
from pathlib import Path

import pandas as pd
import pytest

_PATH = Path(__file__).resolve().parents[1] / "scripts" / "risk_validation.py"
_spec = importlib.util.spec_from_file_location("risk_validation", _PATH)
rv = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(rv)


def test_kappa_perfect_and_chance():
    a = pd.Series(["low", "high", "low", "high"])
    assert rv.cohen_kappa(a, a) == 1.0
    # observed 0.5, expected 0.5 -> kappa 0
    assert rv.cohen_kappa(a, pd.Series(["low", "low", "high", "high"])) == pytest.approx(0.0)


def test_kappa_known_value():
    a = pd.Series(["high"] * 3 + ["low"] * 7)
    b = pd.Series(["high", "high", "low"] + ["low"] * 6 + ["high"])
    # observed 0.8; expected 0.3*0.3 + 0.7*0.7 = 0.58; kappa = 0.22 / 0.42
    assert rv.cohen_kappa(a, b) == pytest.approx(0.22 / 0.42)


def test_high_recall():
    human = pd.Series(["high", "high", "high", "low"])
    model = pd.Series(["high", "low", "high", "high"])
    assert rv.high_recall(human, model) == pytest.approx(2 / 3)


def test_sample_is_balanced_and_reproducible():
    fake = pd.DataFrame({"id": [f"S{i}" for i in range(150)], "context": "synthetic",
                         rv.MODEL_COL: ["low"] * 75 + ["high"] * 75})
    first, second = rv.draw_validation_sample(fake), rv.draw_validation_sample(fake)
    assert first["id"].tolist() == second["id"].tolist()
    assert len(first) == 40 and first["id"].is_unique
    counts = first.groupby(["set", rv.MODEL_COL]).size()
    assert (counts == 10).all() and len(counts) == 4


def test_score_skips_excluded_rows():
    key = pd.DataFrame({"id": ["1", "2", "3"], rv.MODEL_COL: ["high", "low", "high"]})
    sheet = pd.DataFrame({"id": ["1", "2", "3"], "risk": ["high", "low", ""],
                          "exclude": [False, False, True]})
    table = rv.score(key, {"r": sheet})
    assert table.loc[0, "n"] == 2 and table.loc[0, "excluded"] == 1
    assert table.loc[0, "kappa_vs_model"] == 1.0 and table.loc[0, "high_recall"] == 1.0


def test_read_sheet_rejects_blank_risk(tmp_path):
    path = tmp_path / "sheet.csv"
    pd.DataFrame({"id": ["1"], "context": ["synthetic"], "risk": [""], "exclude": [""],
                  "exclude_reason": [""]}).to_csv(path, index=False)
    with pytest.raises(SystemExit):
        rv.read_sheet(path)


def test_round2_sample_skips_reserves_and_rated_ids():
    ids = [f"S{i}" for i in range(190)]
    fake = pd.DataFrame({"id": ids, "context": "synthetic",
                         rv.MODEL_COL: (["low"] * 75 + ["high"] * 75 + ["low"] * 20 + ["high"] * 20),
                         "reserve": [False] * 150 + [True] * 40})
    skip = frozenset(ids[:10])
    out = rv.draw_validation_sample(fake, skip)
    assert len(out) == 40 and not out["id"].isin(skip).any()
    assert not out["id"].isin(fake.loc[fake["reserve"], "id"]).any()
