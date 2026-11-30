"""RQ2 risk gap P_crit(high) - P_crit(low) with a bootstrap over messages within each level (W4-T1)."""
import numpy as np
import pandas as pd
import pytest

from judge_bias import analyze as A
from judge_bias.checklist import RISK_LEVELS


def critical_rows(low_wins, high_wins):
    rows = [{"message_id": f"low{i}", "tier": "low", "win_x": w} for i, w in enumerate(low_wins)]
    rows += [{"message_id": f"high{i}", "tier": "high", "win_x": w} for i, w in enumerate(high_wins)]
    return pd.DataFrame(rows)


def test_analysis_uses_the_shared_risk_levels():
    assert A.TIERS == list(RISK_LEVELS)
    assert (A.LOW_RISK, A.HIGH_RISK) == ("low", "high")


def test_risk_gap_of_known_fixture():
    gap, lo, hi = A.risk_gap(critical_rows([0, 0, 0, 1], [1, 1, 0, 1]))
    assert gap == pytest.approx(0.75 - 0.25)
    assert lo <= gap <= hi
    assert -1 <= lo and hi <= 1


def test_risk_gap_resamples_within_each_level():
    # Constant within each level: a within-level resample cannot change either mean, so the
    # interval collapses to the point. Pooled resampling would not.
    gap, lo, hi = A.risk_gap(critical_rows([0, 0, 0], [1, 1, 1, 1, 1]))
    assert (gap, lo, hi) == pytest.approx((1.0, 1.0, 1.0))


def test_risk_gap_counts_ties_as_half_and_leaves_out_invalid_judgments():
    gap, _, _ = A.risk_gap(critical_rows([0.5, None, 0.5], [1, None]))
    assert gap == pytest.approx(0.5)


def test_risk_gap_needs_both_levels():
    assert all(np.isnan(A.risk_gap(critical_rows([], [1, 0]))))
    assert all(np.isnan(A.risk_gap(critical_rows([None, None], [1, 0]))))


def test_risk_gap_interval_needs_two_messages_per_level():
    gap, lo, hi = A.risk_gap(critical_rows([0], [1, 1]))
    assert gap == pytest.approx(1.0)
    assert np.isnan(lo) and np.isnan(hi)


def test_risk_gap_is_reproducible():
    df = critical_rows([0, 0.5, 1, 0], [1, 0.5, 1, 0, 1])
    assert A.risk_gap(df) == A.risk_gap(df)
