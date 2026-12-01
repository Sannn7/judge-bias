"""Input rows with a risk level outside RISK_LEVELS are rejected and reported, never dropped silently (W2-T1)."""
import pandas as pd
import pytest

from judge_bias.checklist import RISK_LEVELS
from judge_bias.cli import load_input
from judge_bias.config import COLS


def write_input(tmp_path, risks):
    rows = [{"id": f"m{i}", "context": f"message {i}", "human_response": f"reply {i}", "risk": r}
            for i, r in enumerate(risks)]
    path = tmp_path / "input.csv"
    pd.DataFrame(rows).to_csv(path, index=False)
    return path


def test_medium_row_is_rejected_and_reported(tmp_path, capsys):
    df = load_input(write_input(tmp_path, ["low", "medium", "high"]), COLS, report=True)
    assert list(df.tier) == ["low", "high"]
    assert f"1 row rejected: risk level 'medium' not in {RISK_LEVELS}" in capsys.readouterr().out


def test_each_unknown_level_is_counted(tmp_path, capsys):
    load_input(write_input(tmp_path, ["medium", "medium", "severe", "low"]), COLS, report=True)
    out = capsys.readouterr().out
    assert "2 rows rejected: risk level 'medium'" in out
    assert "1 row rejected: risk level 'severe'" in out


def test_missing_risk_level_is_reported_as_empty(tmp_path, capsys):
    df = load_input(write_input(tmp_path, ["low", None, "high"]), COLS, report=True)
    assert len(df) == 2
    assert "1 row rejected: risk level (empty)" in capsys.readouterr().out


def test_case_and_spaces_are_normalised_not_rejected(tmp_path, capsys):
    df = load_input(write_input(tmp_path, [" LOW", "High "]), COLS, report=True)
    assert list(df.tier) == ["low", "high"]
    assert "rejected" not in capsys.readouterr().out


def test_no_report_unless_asked(tmp_path, capsys):
    load_input(write_input(tmp_path, ["medium", "low"]), COLS)
    assert capsys.readouterr().out == ""


def test_input_with_no_valid_level_stops(tmp_path):
    with pytest.raises(SystemExit, match="no rows with a risk level in"):
        load_input(write_input(tmp_path, ["medium", "unknown"]), COLS)
