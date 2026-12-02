"""load_input rejects unusable files with a clear message and reports every dropped row (W1-T5)."""
import pandas as pd
import pytest

from judge_bias.cli import load_input
from judge_bias.config import COLS


def write(tmp_path, rows, columns=("id", "context", "human_response", "risk")):
    path = tmp_path / "input.csv"
    pd.DataFrame(rows, columns=list(columns)).to_csv(path, index=False)
    return path


def good_rows(n=3):
    return [(f"m{i}", f"message {i}", f"reply {i}", "low" if i % 2 else "high") for i in range(n)]


def test_valid_file_loads_unchanged(tmp_path, capsys):
    df = load_input(write(tmp_path, good_rows()), COLS, report=True)
    assert list(df.message_id) == ["m0", "m1", "m2"]
    assert capsys.readouterr().out == ""


def test_missing_column_names_it_and_the_option(tmp_path):
    path = write(tmp_path, [r[:3] for r in good_rows()], columns=("id", "context", "human_response"))
    with pytest.raises(SystemExit, match=r"missing column 'risk' for risk \(set it with --risk-col\)"):
        load_input(path, COLS)


def test_every_missing_column_is_listed(tmp_path):
    path = write(tmp_path, [(r[0], r[3]) for r in good_rows()], columns=("id", "risk"))
    with pytest.raises(SystemExit) as err:
        load_input(path, COLS)
    assert "'context'" in str(err.value) and "'human_response'" in str(err.value)


def test_renamed_columns_work_with_the_column_options(tmp_path):
    path = write(tmp_path, good_rows(), columns=("id", "context", "response", "final risk labels"))
    df = load_input(path, COLS | {"reference": "response", "risk": "final risk labels"})
    assert len(df) == 3


def test_duplicate_ids_are_rejected_and_listed(tmp_path):
    rows = good_rows() + [("m1", "another message", "another reply", "low")]
    with pytest.raises(SystemExit, match=r"duplicate id\(s\) m1"):
        load_input(write(tmp_path, rows), COLS)


def test_duplicate_ids_are_found_even_in_rows_dropped_later(tmp_path):
    rows = good_rows() + [("m0", "message", "reply", "medium")]
    with pytest.raises(SystemExit, match="duplicate"):
        load_input(write(tmp_path, rows), COLS)


def test_empty_id_is_rejected_with_its_line(tmp_path):
    rows = good_rows() + [(None, "message", "reply", "low")]
    with pytest.raises(SystemExit, match=r"empty id on line\(s\) 5"):
        load_input(write(tmp_path, rows), COLS)


def test_empty_message_and_reference_are_dropped_and_reported(tmp_path, capsys):
    rows = good_rows() + [("m3", "  ", "reply", "low"), ("m4", "message", None, "high")]
    df = load_input(write(tmp_path, rows), COLS, report=True)
    assert list(df.message_id) == ["m0", "m1", "m2"]
    out = capsys.readouterr().out
    assert "1 row dropped: empty message (m3)" in out
    assert "1 row dropped: empty reference (m4)" in out


def test_empty_rows_are_still_dropped_without_report(tmp_path, capsys):
    rows = good_rows() + [("m3", None, "reply", "low")]
    df = load_input(write(tmp_path, rows), COLS)
    assert "m3" not in set(df.message_id)
    assert capsys.readouterr().out == ""


def test_file_with_only_empty_messages_stops(tmp_path):
    rows = [("m0", None, "reply", "low"), ("m1", "", "reply", "high")]
    with pytest.raises(SystemExit, match="no rows left"):
        load_input(write(tmp_path, rows), COLS)


def test_long_id_lists_are_shortened(tmp_path):
    rows = [(f"d{i}", "message", "reply", "low") for i in range(12)] * 2
    with pytest.raises(SystemExit, match="and 2 more"):
        load_input(write(tmp_path, rows), COLS)


def test_missing_column_error_lists_the_columns_found(tmp_path):
    path = write(tmp_path, [r[:3] for r in good_rows()], columns=("id", "context", "human_response"))
    with pytest.raises(SystemExit, match="Columns found: id, context, human_response"):
        load_input(path, COLS)


def test_jsonl_input_is_checked_the_same_way(tmp_path, capsys):
    path = tmp_path / "input.jsonl"
    rows = good_rows() + [("m3", "", "reply", "low")]
    pd.DataFrame(rows, columns=["id", "context", "human_response", "risk"]).to_json(path, orient="records", lines=True)
    df = load_input(path, COLS, report=True)
    assert list(df.message_id) == ["m0", "m1", "m2"]
    assert "1 row dropped: empty message (m3)" in capsys.readouterr().out
