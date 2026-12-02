"""The build follows D3: each level's sample first, then reserves in the order they appear in the input (W2-T4).

The reserve rows must already be in the seeded order of the eligible pool; the build never reshuffles.
"""
import argparse

import pandas as pd
import pytest

from judge_bias import cli
from judge_bias.config import COLS


def write_input(tmp_path, rows, with_reserve=True):
    df = pd.DataFrame([{"id": i, "context": f"message {i}", "human_response": f"reply {i}", "risk": t,
                        **({"reserve": r} if with_reserve else {})} for i, t, r in rows])
    path = tmp_path / "input.csv"
    df.to_csv(path, index=False)
    return path


def test_reserve_column_is_read_as_a_flag(tmp_path):
    path = write_input(tmp_path, [("a", "low", False), ("b", "low", "true"), ("c", "high", "yes"), ("d", "high", None)])
    df = cli.load_input(path, COLS)
    assert dict(zip(df.message_id, df.reserve, strict=True)) == {"a": False, "b": True, "c": True, "d": False}


def test_missing_reserve_column_means_no_reserves(tmp_path):
    df = cli.load_input(write_input(tmp_path, [("a", "low", None)], with_reserve=False), COLS)
    assert list(df.reserve) == [False]


def test_build_queue_puts_sample_first_then_reserves_in_file_order(tmp_path):
    rows = [("r2", "low", True), ("s1", "low", False), ("h1", "high", False), ("r1", "low", True), ("s2", "low", False)]
    df = cli.load_input(write_input(tmp_path, rows), COLS)
    assert [r["message_id"] for r in cli.build_queue(df, "low")] == ["s1", "s2", "r2", "r1"]
    assert [r["message_id"] for r in cli.build_queue(df, "high")] == ["h1"]


@pytest.fixture
def run_build(tmp_path, monkeypatch, project_dirs):
    """Run stage_build with build_set stubbed: messages listed in `fail` fail on `core`."""
    project_dirs[1].mkdir()  # main() creates the outputs folder before any stage runs

    def run(rows, per_tier, fail=()):
        attempted = []

        def fake_build_set(row):
            attempted.append(row["message_id"])
            if row["message_id"] in fail:
                return None, "core"
            return [{"message_id": row["message_id"], "tier": row["tier"], "w": w, "s": s, "set_passed": True}
                    for w in (1, 0) for s in (1, 0)], None
        monkeypatch.setattr(cli, "build_set", fake_build_set)
        args = argparse.Namespace(input=str(write_input(tmp_path, rows)), per_tier=per_tier, workers=2,
                                  **{k: None for k in COLS})
        cli.stage_build(args)
        return attempted, pd.read_csv(project_dirs[1] / "build_log.csv")
    return run


def test_failures_are_replaced_by_reserves_in_order(run_build):
    rows = [("s1", "low", False), ("s2", "low", False), ("s3", "low", False),
            ("r1", "low", True), ("r2", "low", True), ("r3", "low", True)]
    attempted, log = run_build(rows, per_tier=3, fail={"s2"})
    assert attempted == ["s1", "s2", "s3", "r1"]             # r2 and r3 are never needed
    assert dict(zip(log.message_id, log.result, strict=True)) == {"s1": "passed", "s2": "core", "s3": "passed",
                                                                  "r1": "passed"}


def test_reserves_are_unused_when_the_sample_passes(run_build):
    rows = [("s1", "high", False), ("s2", "high", False), ("r1", "high", True)]
    attempted, _ = run_build(rows, per_tier=2)
    assert attempted == ["s1", "s2"]


def test_a_smaller_target_takes_the_sample_in_file_order(run_build):
    rows = [(f"s{i}", "low", False) for i in range(5)]
    attempted, _ = run_build(rows, per_tier=2)
    assert attempted == ["s0", "s1"]


def write_ranked(tmp_path, rows):
    df = pd.DataFrame([{"id": i, "context": f"message {i}", "human_response": f"reply {i}", "risk": t,
                        "reserve": r, "reserve_rank": k} for i, t, r, k in rows])
    path = tmp_path / "ranked.csv"
    df.to_csv(path, index=False)
    return path


def test_reserves_follow_reserve_rank_not_file_order(tmp_path):
    rows = [("s1", "low", False, None), ("r3", "low", True, 3), ("r1", "low", True, 1), ("r2", "low", True, 2)]
    df = cli.load_input(write_ranked(tmp_path, rows), COLS)
    assert [r["message_id"] for r in cli.build_queue(df, "low")] == ["s1", "r1", "r2", "r3"]


def test_unranked_reserves_come_after_ranked_ones_in_file_order(tmp_path):
    rows = [("x", "low", True, None), ("r1", "low", True, 1), ("y", "low", True, None)]
    df = cli.load_input(write_ranked(tmp_path, rows), COLS)
    assert [r["message_id"] for r in cli.build_queue(df, "low")] == ["r1", "x", "y"]


def test_missing_rank_is_null_not_nan(tmp_path):
    df = cli.load_input(write_ranked(tmp_path, [("s1", "low", False, None), ("r1", "low", True, 1)]), COLS)
    assert df.set_index("message_id").reserve_rank.to_dict() == {"s1": None, "r1": 1}
