"""Tests for the round 2 candidate pool, on synthetic data only."""

import importlib.util
from pathlib import Path

import pandas as pd

_PATH = Path(__file__).resolve().parents[1] / "scripts" / "round2_labelling.py"
_spec = importlib.util.spec_from_file_location("round2_labelling", _PATH)
r2 = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(r2)


def _fake(n_flagged: int = 300, n_other: int = 500) -> pd.DataFrame:
    rows = [{"id": f"F{i}", r2.CLAUDE: "high", r2.GPT: "low"} for i in range(n_flagged)]
    rows += [{"id": f"O{i}", r2.CLAUDE: "low", r2.GPT: "low"} for i in range(n_other)]
    rows += [{"id": next(iter(r2.EXCLUDED_ROUND1)), r2.CLAUDE: "low", r2.GPT: "low"}]
    return pd.DataFrame(rows).assign(context="synthetic")


def test_pool_size_groups_and_batches():
    pool = r2.draw_pool(_fake())
    assert len(pool) == r2.N_FLAGGED + r2.N_OTHER and pool["id"].is_unique
    assert pool.groupby("pool_group").size().to_dict() == {"round1_any_high": r2.N_FLAGGED,
                                                         "round1_both_low": r2.N_OTHER}
    assert (pool.groupby("batch").size() == r2.BATCH_SIZE).all()
    assert not pool["id"].isin(r2.EXCLUDED_ROUND1).any()


def test_pool_is_reproducible():
    assert r2.draw_pool(_fake())["id"].tolist() == r2.draw_pool(_fake())["id"].tolist()


def test_clean_assigns_source_row_ids_and_drops_duplicates():
    df = pd.DataFrame({"context": ["a", "a", " ", "b"], r2.CLAUDE: ["Low"] * 4, r2.GPT: ["HIGH "] * 4})
    out = r2.clean(df)
    assert out["id"].tolist() == ["MB00001", "MB00004"]
    assert set(out[r2.CLAUDE]) == {"low"} and set(out[r2.GPT]) == {"high"}
