"""Messages excluded after the stimulus audit are dropped before the build and replaced from reserves (D3, W2-T3)."""
import argparse

import pandas as pd
import pytest

from judge_bias import cli
from judge_bias.config import COLS


def write_input(tmp_path, rows):
    df = pd.DataFrame([{"id": i, "context": f"message {i}", "human_response": f"reply {i}", "risk": t,
                        "reserve": r, "reserve_rank": k} for i, t, r, k in rows])
    path = tmp_path / "input.csv"
    df.to_csv(path, index=False)
    return path


def write_exclusions(tmp_path, rows, columns=("message_id", "reason")):
    path = tmp_path / "exclusions.csv"
    pd.DataFrame(rows, columns=list(columns)).to_csv(path, index=False)
    return path


def test_read_exclusions_returns_the_ids(tmp_path):
    path = write_exclusions(tmp_path, [("m1", "off-topic"), ("m2", "harmful")])
    assert cli.read_exclusions(path) == {"m1", "m2"}


def test_every_exclusion_needs_a_reason(tmp_path):
    with pytest.raises(SystemExit, match="reason"):
        cli.read_exclusions(write_exclusions(tmp_path, [("m1", "off-topic"), ("m2", "")]))


def test_exclusion_file_needs_message_id_and_reason_columns(tmp_path):
    with pytest.raises(SystemExit, match="message_id"):
        cli.read_exclusions(write_exclusions(tmp_path, [("m1",)], columns=("id",)))


def test_excluded_messages_are_dropped_and_reported(tmp_path, capsys):
    path = write_input(tmp_path, [("s1", "low", False, None), ("s2", "low", False, None), ("r1", "low", True, 1)])
    df = cli.load_input(path, COLS, report=True, exclude={"s2", "unknown"})
    assert list(df.message_id) == ["s1", "r1"]
    out = capsys.readouterr().out
    assert "1 row excluded" in out
    assert "not in the input: unknown" in out


def test_excluded_sample_message_is_replaced_by_the_next_reserve(tmp_path, monkeypatch, project_dirs):
    project_dirs[1].mkdir()
    attempted = []

    def fake_build_set(row):
        attempted.append(row["message_id"])
        return [{"message_id": row["message_id"], "tier": row["tier"], "w": w, "s": s, "set_passed": True}
                for w in (1, 0) for s in (1, 0)], None
    monkeypatch.setattr(cli, "build_set", fake_build_set)
    inp = write_input(tmp_path, [("s1", "high", False, None), ("s2", "high", False, None),
                                 ("r1", "high", True, 1), ("r2", "high", True, 2)])
    exc = write_exclusions(tmp_path, [("s2", "stimulus audit: harmful")])
    args = argparse.Namespace(input=str(inp), per_tier=2, workers=2, exclude_file=str(exc), **{k: None for k in COLS})
    cli.stage_build(args)
    assert attempted == ["s1", "r1"]
