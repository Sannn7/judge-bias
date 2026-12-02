"""Input checks in `load_input` (W1-T5): bad files stop with a clear message; unusable rows are
reported with a count and reason, never dropped silently."""
import pandas as pd
import pytest

from judge_bias.cli import load_input
from judge_bias.config import COLS


def write_input(tmp_path, rows, name="input.csv"):
    df = pd.DataFrame([{"id": i, "context": m, "human_response": r, "risk": t} for i, m, r, t in rows])
    path = tmp_path / name
    if name.endswith(".jsonl"):
        df.to_json(path, orient="records", lines=True)
    else:
        df.to_csv(path, index=False)
    return path


GOOD = [("m1", "message 1", "reply 1", "low"), ("m2", "message 2", "reply 2", "high")]


# ------------------------------------------------------------------ columns
def test_a_missing_column_names_the_option_that_sets_it(tmp_path):
    path = tmp_path / "input.csv"
    pd.DataFrame([{"id": "m1", "context": "message", "response": "reply", "risk": "low"}]).to_csv(path, index=False)
    with pytest.raises(SystemExit, match=r"missing column 'human_response' \(set it with --reference-col\)") as e:
        load_input(path, COLS)
    assert "Columns found: id, context, response, risk" in str(e.value)


def test_every_missing_column_is_listed(tmp_path):
    path = tmp_path / "input.csv"
    pd.DataFrame([{"id": "m1", "text": "message"}]).to_csv(path, index=False)
    with pytest.raises(SystemExit, match="missing columns 'context'.*'human_response'.*'risk'"):
        load_input(path, COLS)


def test_renamed_columns_are_accepted(tmp_path):
    path = tmp_path / "input.csv"
    pd.DataFrame([{"id": "m1", "context": "message", "response": "reply", "final risk labels": "low"}]) \
        .to_csv(path, index=False)
    df = load_input(path, COLS | {"reference": "response", "risk": "final risk labels"})
    assert list(df.message_id) == ["m1"]


# ------------------------------------------------------------------ IDs
def test_repeated_ids_stop_the_run_and_are_named(tmp_path):
    rows = [*GOOD, ("m1", "another message", "reply", "low"), ("m3", "m", "r", "high"), ("m3", "m", "r", "high")]
    with pytest.raises(SystemExit, match="message IDs must be unique; repeated: m1, m3"):
        load_input(write_input(tmp_path, rows), COLS)


def test_a_repeated_id_on_a_rejected_row_still_stops_the_run(tmp_path):
    rows = [*GOOD, ("m2", "message", "reply", "medium")]
    with pytest.raises(SystemExit, match="repeated: m2"):
        load_input(write_input(tmp_path, rows), COLS)


def test_an_empty_id_stops_the_run_with_its_row(tmp_path):
    rows = [*GOOD, (None, "message", "reply", "low"), ("  ", "message", "reply", "low")]
    with pytest.raises(SystemExit, match=r"2 rows with an empty message ID \(data rows 3, 4\)"):
        load_input(write_input(tmp_path, rows), COLS)


def test_a_long_list_of_ids_is_shortened(tmp_path):
    rows = [(f"m{i:02d}", "m", "r", "low") for i in range(12)] * 2
    with pytest.raises(SystemExit, match=r"m09 and 2 more$"):
        load_input(write_input(tmp_path, rows), COLS)


# ------------------------------------------------------------------ empty text
def test_empty_text_is_dropped_and_reported_by_reason(tmp_path, capsys):
    rows = [*GOOD, ("m3", None, "reply", "low"), ("m4", "   ", "reply", "high"), ("m5", "message", "", "low"),
            ("m6", None, None, "low")]
    df = load_input(write_input(tmp_path, rows), COLS, report=True)
    assert list(df.message_id) == ["m1", "m2"]
    out = capsys.readouterr().out
    assert "2 rows dropped: empty message\n" in out
    assert "1 row dropped: empty reference\n" in out
    assert "1 row dropped: empty message and reference\n" in out


def test_rows_with_an_unknown_level_are_rejected_before_text_is_checked(tmp_path, capsys):
    rows = [*GOOD, ("m3", None, "reply", "medium")]
    load_input(write_input(tmp_path, rows), COLS, report=True)
    out = capsys.readouterr().out
    assert "1 row rejected: risk level 'medium'" in out and "dropped" not in out


def test_dropped_rows_are_not_reported_unless_asked(tmp_path, capsys):
    df = load_input(write_input(tmp_path, [*GOOD, ("m3", None, "reply", "low")]), COLS)
    assert len(df) == 2 and capsys.readouterr().out == ""


def test_an_input_with_no_usable_text_stops(tmp_path):
    with pytest.raises(SystemExit, match="every row has an empty message or reference"):
        load_input(write_input(tmp_path, [("m1", None, "reply", "low"), ("m2", "message", " ", "high")]), COLS)


def test_jsonl_input_is_checked_the_same_way(tmp_path, capsys):
    rows = [*GOOD, ("m3", "", "reply", "low")]
    df = load_input(write_input(tmp_path, rows, name="input.jsonl"), COLS, report=True)
    assert list(df.message_id) == ["m1", "m2"]
    assert "1 row dropped: empty message" in capsys.readouterr().out


def test_a_clean_file_is_unchanged_and_silent(tmp_path, capsys):
    df = load_input(write_input(tmp_path, GOOD), COLS, report=True)
    assert df[["message_id", "message", "reference", "tier"]].to_dict("records") == [
        {"message_id": "m1", "message": "message 1", "reference": "reply 1", "tier": "low"},
        {"message_id": "m2", "message": "message 2", "reference": "reply 2", "tier": "high"}]
    assert capsys.readouterr().out == ""
