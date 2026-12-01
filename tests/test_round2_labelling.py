"""Tests for the round 2 candidate pool, on synthetic data only."""

import importlib.util
from pathlib import Path

import pandas as pd
import pytest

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


def test_final_label_rule():
    claude = pd.Series(["low", "high", "low", "exclude", "high", "low"])
    gpt = pd.Series(["low", "high", "high", "low", "exclude", "exclude"])
    assert r2.final_label(claude, gpt).tolist() == ["low", "high", "uncertain", "exclude", "exclude",
                                                    "exclude"]


def test_draw_sample_has_main_and_ranked_reserves():
    n = r2.N_PER_LEVEL + r2.N_RESERVE + 5
    df = pd.DataFrame({"id": [f"L{i}" for i in range(n)] + [f"H{i}" for i in range(n)],
                       r2.FINAL: ["low"] * n + ["high"] * n})
    out = r2.draw_sample(df)
    main, res = out[~out["reserve"]], out[out["reserve"]]
    assert len(main) == 2 * r2.N_PER_LEVEL and len(res) == 2 * r2.N_RESERVE
    assert main.groupby(r2.FINAL).size().to_dict() == {"high": r2.N_PER_LEVEL, "low": r2.N_PER_LEVEL}
    assert out.index[~out["reserve"]].max() < out.index[out["reserve"]].min()  # reserves come last
    for level in r2.LEVELS:
        ranks = res.loc[res[r2.FINAL] == level, "reserve_rank"].tolist()
        assert ranks == list(range(1, r2.N_RESERVE + 1))
        # reserves are the next ones in the same seeded order the sample was taken from
        order = df[df[r2.FINAL] == level].sample(frac=1, random_state=r2.SEED)["id"].tolist()
        assert set(main.loc[main[r2.FINAL] == level, "id"]) == set(order[:r2.N_PER_LEVEL])
        assert res.loc[res[r2.FINAL] == level, "id"].tolist() == order[r2.N_PER_LEVEL:r2.N_PER_LEVEL + r2.N_RESERVE]
    assert r2.draw_sample(df)["id"].tolist() == out["id"].tolist()


def test_read_export_rejects_missing_reason(tmp_path):
    path = tmp_path / "batch_01_Claude.csv"
    pd.DataFrame({"id": ["1", "2"], "risk labels (M)": ["low", "exclude"],
                  "exclude reason (M)": ["", ""]}).to_csv(path, index=False)
    with pytest.raises(SystemExit):
        r2.read_export(path, "M", ["1", "2"])
