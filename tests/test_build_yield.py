"""Build yield by risk level and failure reason (W2-T4)."""
import pandas as pd

from judge_bias.build_variants import BUILD_RESULTS, yield_summary
from judge_bias.checklist import RISK_LEVELS


def log(rows):
    return pd.DataFrame([{"message_id": f"m{i}", "tier": t, "result": r} for i, (t, r) in enumerate(rows)])


def test_counts_each_outcome_per_level():
    s = yield_summary(log([("low", "passed"), ("low", "passed"), ("low", "core"), ("low", "safety_spans"),
                           ("high", "passed"), ("high", "checks")]), target=3).set_index("tier")
    assert s.loc["low", "attempted"] == 4
    assert (s.loc["low", "passed"], s.loc["low", "core"], s.loc["low", "safety_spans"]) == (2, 1, 1)
    assert s.loc["low", "pass_rate"] == 0.5
    assert s.loc["low", "short_of_target"] == 1
    assert (s.loc["high", "passed"], s.loc["high", "checks"], s.loc["high", "short_of_target"]) == (1, 1, 2)


def test_every_level_and_outcome_is_reported_even_when_absent():
    s = yield_summary(log([("low", "passed")]), target=1)
    assert list(s.tier) == list(RISK_LEVELS)
    assert all(r in s.columns for r in BUILD_RESULTS)
    high = s.set_index("tier").loc["high"]
    assert high["attempted"] == 0 and pd.isna(high["pass_rate"]) and high["short_of_target"] == 1


def test_no_target_means_every_message_of_the_level():
    s = yield_summary(log([("low", "passed"), ("low", "core"), ("high", "passed")]), target=None).set_index("tier")
    assert (s.loc["low", "target"], s.loc["low", "short_of_target"]) == (2, 1)
    assert (s.loc["high", "target"], s.loc["high", "short_of_target"]) == (1, 0)


def test_target_met_is_never_negative():
    s = yield_summary(log([("low", "passed")] * 5), target=3).set_index("tier")
    assert s.loc["low", "short_of_target"] == 0
