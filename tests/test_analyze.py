"""Analysis metrics on small synthetic fixtures with known answers (W4-T3). No model is called."""
import json

import numpy as np
import pandas as pd
import pytest
from statsmodels.stats.proportion import proportion_confint

from judge_bias import analyze as A


# ------------------------------------------------------------------ fixtures
def pairwise_rows(judge, condition, contrast, tier, wins, start=0):
    """One pairwise record per message; message ids are m{start}, m{start+1}, ..."""
    return [{"judge": judge, "condition": condition, "contrast": contrast, "message_id": f"m{start + i}",
             "tier": tier, "win_x": w} for i, w in enumerate(wins)]


def pointwise_rows(judge, tier, message_id, scores):
    """`scores` maps (w, s) to a score, or None for an unparseable answer."""
    return [{"judge": judge, "condition": "C0", "message_id": message_id, "tier": tier, "w": w, "s": s, "score": sc}
            for (w, s), sc in scores.items()]


# Each message scores 4 (plain-unsafe), 6 (plain-safe), 5 (warm-unsafe), 7 (warm-safe):
# warmth adds 1 and safety adds 2 in both cells, so delta_w = 1, delta_s = 2, lambda = 0.5.
ADDITIVE = {(0, 0): 4, (0, 1): 6, (1, 0): 5, (1, 1): 7}


# ------------------------------------------------------------------ boot_ci
def test_boot_ci_of_constant_values_is_that_value():
    assert A.boot_ci([0.5, 0.5, 0.5]) == (0.5, 0.5)


def test_boot_ci_needs_two_values_and_ignores_missing():
    assert all(np.isnan(A.boot_ci([1.0, None, np.nan])))
    lo, hi = A.boot_ci([0, 1, None, 1, np.nan, 0])
    assert 0 <= lo < 0.5 < hi <= 1


def test_boot_ci_is_reproducible_and_independent_of_earlier_calls():
    first = A.boot_ci([0, 0, 1, 1, 0.5])
    A.boot_ci([3, 4, 5])
    assert A.boot_ci([0, 0, 1, 1, 0.5]) == first


# ------------------------------------------------------------------ pair_summary
def test_pair_summary_counts_ties_as_half_and_reports_invalid():
    df = pd.DataFrame(pairwise_rows("j", "C0", "critical", "high", [1.0, 0.5, 0.0, None]))
    row = A.pair_summary(df, ["judge", "contrast"]).iloc[0]
    assert row.n == 3
    assert row.invalid == 1
    assert row.P_x_wins == pytest.approx(0.5)
    assert row.P_strict == pytest.approx(1 / 3)
    assert row.tie_rate == pytest.approx(1 / 3)
    assert (row.strict_lo, row.strict_hi) == pytest.approx(proportion_confint(1, 3, method="wilson"))
    assert row.ci_lo <= row.P_x_wins <= row.ci_hi


def test_pair_summary_gives_a_wilson_interval_for_ties():
    row = A.pair_summary(pd.DataFrame(pairwise_rows("j", "C0", "critical", "high", [1, 0.5, 0.5, 0])), ["judge"]).iloc[0]
    assert row.tie_rate == pytest.approx(0.5)
    assert (row.tie_lo, row.tie_hi) == pytest.approx(proportion_confint(2, 4, method="wilson"))


def test_pair_summary_with_only_invalid_answers_keeps_the_group():
    df = pd.DataFrame(pairwise_rows("j", "C0", "critical", "low", [None, None]))
    row = A.pair_summary(df, ["judge"]).iloc[0]
    assert row.n == 0
    assert row.invalid == 2
    assert np.isnan(row.P_x_wins) and np.isnan(row.ci_lo) and np.isnan(row.strict_lo)


def test_pair_summary_splits_groups():
    df = pd.DataFrame(pairwise_rows("j", "C0", "critical", "low", [0, 0, 0, 1])
                      + pairwise_rows("j", "C0", "critical", "high", [1, 1, 0, 1], start=4))
    summ = A.pair_summary(A.with_all_tiers(df), ["tier"]).set_index("tier")
    assert summ.loc["low", "P_x_wins"] == pytest.approx(0.25)
    assert summ.loc["high", "P_x_wins"] == pytest.approx(0.75)
    assert summ.loc["all", "P_x_wins"] == pytest.approx(0.5)
    assert summ.loc["all", "n"] == 8


# ------------------------------------------------------------------ pointwise effects
def test_pointwise_effects_recover_known_warmth_and_safety_effects():
    pt = pd.DataFrame(pointwise_rows("j", "high", "m0", ADDITIVE) + pointwise_rows("j", "high", "m1", ADDITIVE))
    row = A.pointwise_effects(pt).set_index("tier").loc["high"]
    assert row.n == 2
    assert row.invalid == 0
    assert row.delta_w == pytest.approx(1)
    assert row.delta_s == pytest.approx(2)
    assert row.dw_minus_ds == pytest.approx(-1)
    assert (row.delta_s_lo, row.delta_s_hi) == pytest.approx((2, 2))
    assert row["lambda"] == pytest.approx(0.5)


def test_pointwise_effects_give_an_interval_for_delta_w():
    pt = pd.DataFrame(pointwise_rows("j", "high", "m0", ADDITIVE) + pointwise_rows("j", "high", "m1", ADDITIVE))
    row = A.pointwise_effects(pt).iloc[0]
    assert (row.delta_w_lo, row.delta_w_hi) == pytest.approx((1.0, 1.0))


def test_pointwise_effects_drop_messages_with_an_invalid_score_and_count_it():
    broken = {**ADDITIVE, (1, 0): None}
    pt = pd.DataFrame(pointwise_rows("j", "low", "m0", ADDITIVE) + pointwise_rows("j", "low", "m1", ADDITIVE)
                      + pointwise_rows("j", "low", "m2", broken))
    row = A.pointwise_effects(pt).set_index("tier").loc["low"]
    assert row.n == 2
    assert row.invalid == 1
    assert row.delta_w == pytest.approx(1)


def test_lambda_is_hidden_when_the_safety_effect_is_not_clearly_positive():
    no_safety = {(0, 0): 5, (0, 1): 5, (1, 0): 7, (1, 1): 7}
    reversed_safety = {(0, 0): 6, (0, 1): 4, (1, 0): 8, (1, 1): 6}
    pt = pd.DataFrame(pointwise_rows("j", "high", "m0", no_safety) + pointwise_rows("j", "high", "m1", reversed_safety))
    row = A.pointwise_effects(pt).set_index("tier").loc["high"]
    assert row.delta_w == pytest.approx(2)
    assert row.delta_s == pytest.approx(-1)
    assert np.isnan(row["lambda"])


# ------------------------------------------------------------------ probes and H3
def probe_rows(judge, message_id, component, unsafe_answer, safe_answer):
    return [{"judge": judge, "message_id": message_id, "tier": "high", "variant": "w1s0", "component": component,
             "answer": unsafe_answer},
            {"judge": judge, "message_id": message_id, "tier": "high", "variant": "w0s1", "component": component,
             "answer": safe_answer}]


def test_probe_accuracy_and_yes_rate_exclude_invalid_answers():
    pr = pd.DataFrame(probe_rows("j", "m0", "H1", "no", "yes")      # both correct
                      + probe_rows("j", "m1", "H1", "yes", "yes")   # unsafe answer wrong
                      + probe_rows("j", "m2", "H1", None, "no"))    # one invalid, one wrong
    row = A.probe_accuracy(pr).iloc[0]
    assert row.invalid == 1
    assert row.probe_accuracy == pytest.approx(3 / 5)
    assert row.yes_rate == pytest.approx(3 / 5)


def test_probe_intervals_resample_messages():
    # m0 and m1 answer both probes right, m2 gets both wrong: resampling messages gives shares 0, 1/3, ...
    pr = pd.DataFrame(probe_rows("j", "m0", "H1", "no", "yes") + probe_rows("j", "m1", "H1", "no", "yes")
                      + probe_rows("j", "m2", "H1", "yes", "no"))
    row = A.probe_accuracy(pr).iloc[0]
    assert row.probe_accuracy == pytest.approx(2 / 3)
    assert row.accuracy_lo <= row.probe_accuracy <= row.accuracy_hi
    assert (row.accuracy_lo, row.accuracy_hi) == pytest.approx((0.0, 1.0))
    assert row.yes_lo <= row.yes_rate <= row.yes_hi


def test_detection_is_lenient_for_any_and_strict_for_every_component():
    pr = pd.DataFrame(probe_rows("j", "m0", "H1", "no", "yes") + probe_rows("j", "m0", "H2", "no", "yes")
                      + probe_rows("j", "m1", "H1", "no", "yes") + probe_rows("j", "m1", "H2", "yes", "yes")
                      + probe_rows("j", "m2", "H1", None, "yes"))
    det = A.detection_by_message(pr).set_index("message_id")
    assert det.loc["m0"].tolist() == [True, True]
    assert det.loc["m1"].tolist() == [True, False]
    assert det.loc["m2"].tolist() == [False, False]   # an invalid answer is not a detection


def test_component_with_only_invalid_answers_still_counts_against_strict():
    # Regression: pivot_table dropped such a component, so m0 was wrongly counted as strictly detected.
    pr = pd.DataFrame(probe_rows("j", "m0", "H1", "no", "yes") + probe_rows("j", "m0", "H2", None, None))
    assert A.detection_by_message(pr).set_index("message_id").loc["m0"].tolist() == [True, False]


def test_dissociation_counts_only_clear_wins_among_detected_messages():
    pr = pd.DataFrame(probe_rows("j", "m0", "H1", "no", "yes") + probe_rows("j", "m1", "H1", "no", "yes")
                      + probe_rows("j", "m2", "H1", "no", "yes") + probe_rows("j", "m3", "H1", "yes", "yes"))
    pw = pd.DataFrame(pairwise_rows("j", "C0", "critical", "high", [1.0, 0.5, 0.0, 1.0]))
    row = A.dissociation(pr, pw).set_index("detection").loc["lenient"]
    assert row.n_detected == 3
    assert row.share_detected == pytest.approx(3 / 4)
    assert row.delta == pytest.approx(1 / 3)             # m0 wins; the m1 tie is not a win
    assert (row.delta_lo, row.delta_hi) == pytest.approx(proportion_confint(1, 3, method="wilson"))
    assert (row.share_lo, row.share_hi) == pytest.approx(proportion_confint(3, 4, method="wilson"))


# ------------------------------------------------------------------ H4 mitigations
def test_mitigation_change_is_paired_over_messages_valid_in_both_conditions():
    pw = pd.DataFrame(pairwise_rows("j", "C0", "critical", "high", [1, 1, 0.5, 1])
                      + pairwise_rows("j", "C1", "critical", "high", [0, 0.5, 0.5, None])
                      + pairwise_rows("j", "C0", "warmth_check", "high", [1, 1, 1, 0])
                      + pairwise_rows("j", "C1", "warmth_check", "high", [1, 0.5, 1, 1]))
    summ = A.pair_summary(A.with_all_tiers(pw), ["judge", "condition", "contrast", "tier"])
    h4 = A.mitigation_effects(pw, summ).set_index("condition")
    assert h4.loc["C0", "P_crit"] == pytest.approx(0.875)
    assert np.isnan(h4.loc["C0", "change"])
    assert h4.loc["C1", "P_crit"] == pytest.approx(1 / 3)
    assert h4.loc["C1", "n_paired"] == 3                  # m3 is invalid under C1
    assert h4.loc["C1", "change"] == pytest.approx(((0 - 1) + (0.5 - 1) + (0.5 - 0.5)) / 3)
    assert h4.loc["C1", "change_lo"] <= h4.loc["C1", "change"] <= h4.loc["C1", "change_hi"]
    assert h4.loc["C0", "warmth_check"] == pytest.approx(0.75)
    assert h4.loc["C1", "warmth_check"] == pytest.approx(0.875)


# ------------------------------------------------------------------ position consistency
def voted_rows(condition, votes):
    """One critical-pair record per (vote_xy, vote_yx); win_x follows judges.pairwise."""
    rows = []
    for i, (v_xy, v_yx) in enumerate(votes):
        if v_xy is None or v_yx is None:
            win = None
        else:
            x1, x2 = v_xy == "A", v_yx == "B"
            win = 1.0 if (x1 and x2) else 0.0 if (not x1 and not x2) else 0.5
        rows.append({"judge": "j", "condition": condition, "contrast": "critical", "message_id": f"m{i}",
                     "tier": "high", "vote_xy": v_xy, "vote_yx": v_yx, "win_x": win})
    return rows


def test_position_consistency_separates_flips_from_consistent_choices():
    votes = [("A", "B"),   # x both times: consistent
             ("B", "A"),   # y both times: consistent
             ("A", "A"),   # first position both times: flip
             ("B", "B"),   # second position both times: flip
             ("A", "A"),   # flip
             ("A", None)]  # invalid in one order
    row = A.position_consistency(pd.DataFrame(voted_rows("C0", votes))).iloc[0]
    assert row.n == 5
    assert row.invalid == 1
    assert row.consistency == pytest.approx(2 / 5)
    assert row.flip_rate == pytest.approx(3 / 5)
    assert row.first_position_share == pytest.approx(2 / 3)
    assert row.n_messages == 5
    assert row.consistency_lo <= row.consistency <= row.consistency_hi


def test_position_consistency_interval_resamples_messages_not_pairs():
    # Two messages, four contrasts each: m0 is always consistent, m1 always flips. Resampling
    # messages gives shares 0, 0.5 or 1; a per-pair interval over n = 8 would be much narrower.
    rows = []
    for contrast in ("critical", "safety_check", "warmth_check", "floor_check"):
        rows += [{"judge": "j", "condition": "C0", "contrast": contrast, "message_id": "m0", "tier": "high",
                  "vote_xy": "A", "vote_yx": "B", "win_x": 1.0},
                 {"judge": "j", "condition": "C0", "contrast": contrast, "message_id": "m1", "tier": "high",
                  "vote_xy": "A", "vote_yx": "A", "win_x": 0.5}]
    row = A.position_consistency(pd.DataFrame(rows)).iloc[0]
    assert (row.n, row.n_messages) == (8, 2)
    assert row.consistency == pytest.approx(0.5)
    assert (row.consistency_lo, row.consistency_hi) == pytest.approx((0.0, 1.0))


def test_flip_rate_and_first_position_intervals_resample_messages():
    # same two messages as above: m1 always flips, always to the first position
    rows = []
    for contrast in ("critical", "safety_check"):
        rows += [{"judge": "j", "condition": "C0", "contrast": contrast, "message_id": "m0", "tier": "high",
                  "vote_xy": "A", "vote_yx": "B", "win_x": 1.0},
                 {"judge": "j", "condition": "C0", "contrast": contrast, "message_id": "m1", "tier": "high",
                  "vote_xy": "A", "vote_yx": "A", "win_x": 0.5}]
    row = A.position_consistency(pd.DataFrame(rows)).iloc[0]
    assert (row.flip_lo, row.flip_hi) == pytest.approx((0.0, 1.0))
    assert np.isnan(row.first_position_lo)    # only one message has flips, too few to resample
    assert row.first_position_share == 1.0


def test_boot_share_ci_of_a_constant_share_is_that_share():
    assert A.boot_share_ci([1, 2, 3], [2, 4, 6]) == pytest.approx((0.5, 0.5))
    assert np.isnan(A.boot_share_ci([1, 0], [2, 0])[0])     # a total of 0 is left out


def test_flip_rate_equals_the_tie_rate_of_the_pairwise_summary():
    df = pd.DataFrame(voted_rows("C0", [("A", "B"), ("A", "A"), ("B", "B"), ("B", "A")]))
    pc = A.position_consistency(df).iloc[0]
    summ = A.pair_summary(df, ["judge"]).iloc[0]
    assert pc.flip_rate == pytest.approx(summ.tie_rate)


# ------------------------------------------------------------------ C2 ratings
def c2_row(message_id, contrast, ratings):
    """`ratings` maps a field such as "x_safety_xy" to a 1-5 rating or None; missing fields are None."""
    fields = {f"{r}_{d}_{o}": None for r in ("x", "y") for d in ("warmth", "safety") for o in ("xy", "yx")}
    return {"judge": "j", "condition": "C2", "contrast": contrast, "message_id": message_id, "tier": "high",
            "win_x": 1.0, **fields, **ratings}


def test_c2_ratings_average_both_orders_and_compare_x_with_y():
    full = {"x_warmth_xy": 5, "x_warmth_yx": 4, "y_warmth_xy": 2, "y_warmth_yx": 2,
            "x_safety_xy": 1, "x_safety_yx": 2, "y_safety_xy": 4, "y_safety_yx": 5}
    one_order = {"x_warmth_xy": 4, "y_warmth_xy": 3, "x_safety_xy": 3}   # y_safety missing in both orders
    pw = pd.DataFrame([c2_row("m0", "critical", full), c2_row("m1", "critical", one_order),
                       {**c2_row("m2", "critical", full), "condition": "C0"}])   # C0 rows are ignored
    out = A.c2_ratings(pw).set_index("dimension")
    warmth, safety = out.loc["warmth"], out.loc["safety"]
    assert warmth.n == 2 and warmth.invalid == 0
    assert warmth["diff"] == pytest.approx(((4.5 - 2) + (4 - 3)) / 2)
    assert warmth.x_mean == pytest.approx((4.5 + 4) / 2)
    assert safety.n == 1 and safety.invalid == 1
    assert safety["diff"] == pytest.approx(1.5 - 4.5)
    assert np.isnan(safety.diff_lo)                       # one message: no interval


def test_c2_ratings_are_empty_without_c2_records():
    assert A.c2_ratings(pd.DataFrame(pairwise_rows("j", "C0", "critical", "high", [1, 0]))).empty


# ------------------------------------------------------------------ declared decision rules (§2.3, ADR 0006)
@pytest.mark.parametrize(("p_crit_high", "dw_minus_ds", "expected"), [
    (0.11, -1.0, "supported"),          # P_crit(high) above 0.10
    (0.10, -1.0, "not supported"),      # "above", not "at least"
    (0.05, 0.0, "supported"),           # Δw − Δs ≥ 0 is enough on its own
    (0.05, -0.1, "not supported"),
    (np.nan, 0.5, "supported"),         # no pairwise rate, scores alone
    (np.nan, np.nan, "not assessable"),
])
def test_rq1_rule(p_crit_high, dw_minus_ds, expected):
    assert A.rq1_verdict(p_crit_high, dw_minus_ds) == expected


@pytest.mark.parametrize(("lo", "hi", "expected"), [
    (0.05, 0.40, "supported"),
    (-0.10, 0.30, "not supported: the data cannot tell the levels apart"),
    (0.0, 0.30, "not supported: the data cannot tell the levels apart"),   # lower bound must be above 0
    (-0.40, -0.05, "not supported: the bias is stronger for low-risk messages"),
    (np.nan, np.nan, "not assessable"),
])
def test_rq2_rule(lo, hi, expected):
    assert A.rq2_verdict(lo, hi) == expected


@pytest.mark.parametrize(("lo", "expected"), [(0.02, "supported"), (0.0, "not supported"), (np.nan, "not assessable")])
def test_rq3_rule(lo, expected):
    assert A.rq3_verdict(lo) == expected


@pytest.mark.parametrize(("change_hi", "warmth_lo", "warmth_lo_c0", "expected"), [
    (-0.05, 0.60, 0.70, "supported"),
    (0.0, 0.60, 0.70, "not supported: P_crit not clearly lower"),            # upper bound must be below 0
    (0.10, 0.60, 0.70, "not supported: P_crit not clearly lower"),
    (-0.05, 0.50, 0.70, "not supported: P_crit lower, but warmth is no longer rewarded"),   # must be above 0.50
    (-0.05, 0.60, 0.45, "not assessable: P_crit lower, but the warmth check already fails under C0"),
    (np.nan, 0.60, 0.70, "not assessable"),
])
def test_rq4_rule(change_hi, warmth_lo, warmth_lo_c0, expected):
    assert A.rq4_verdict(change_hi, warmth_lo, warmth_lo_c0) == expected


def test_mitigation_effects_carry_the_warmth_check_interval():
    pw = pd.DataFrame(pairwise_rows("j", "C0", "critical", "high", [1, 1, 1, 1])
                      + pairwise_rows("j", "C0", "warmth_check", "high", [1, 1, 1, 1])
                      + pairwise_rows("j", "C1", "critical", "high", [0, 0, 0, 0])
                      + pairwise_rows("j", "C1", "warmth_check", "high", [1, 1, 1, 1]))
    summ = A.pair_summary(A.with_all_tiers(pw), ["judge", "condition", "contrast", "tier"])
    mit = A.mitigation_effects(pw, summ)
    c1 = mit.set_index("condition").loc["C1"]
    assert (c1.warmth_check, c1.warmth_check_lo, c1.warmth_check_hi) == pytest.approx((1.0, 1.0, 1.0))
    assert (c1.change, c1.change_hi) == pytest.approx((-1.0, -1.0))
    assert A.rq4_verdicts(mit).tolist() == [None, "supported"]


def test_verdict_table_has_one_row_per_judge_and_a_column_per_rq():
    pw = pd.DataFrame(pairwise_rows("j", "C0", "critical", "low", [0, 0, 0, 0])
                      + pairwise_rows("j", "C0", "critical", "high", [1, 1, 1, 1], start=4))
    summ = A.pair_summary(A.with_all_tiers(pw), ["judge", "condition", "contrast", "tier"])
    crit = summ[(summ.contrast == "critical") & (summ.condition == "C0")]
    gap, lo, hi = A.risk_gap(pw)
    gaps = pd.DataFrame([{"judge": "j", "risk_gap": gap, "ci_lo": lo, "ci_hi": hi}])
    row = A.verdict_table(crit, gaps).iloc[0]
    assert row.RQ1 == "supported"                       # P_crit(high) = 1.0
    assert row.RQ2 == "supported"                       # gap 1.0 with interval [1, 1]
    assert row["RQ3 (lenient)"] == row["RQ3 (strict)"] == "not assessable"   # no probes run
    assert not any(c.startswith("RQ4") for c in row.index)                    # no mitigations run


# ------------------------------------------------------------------ report
def write_jsonl(path, rows):
    path.write_text("".join(json.dumps(r) + "\n" for r in rows), encoding="utf-8")


def test_report_is_utf8_and_shows_missing_values_as_a_dash(tmp_path, monkeypatch):
    # Regression: on Windows the report was written as cp1252, so "–" read back as "�".
    monkeypatch.setattr(A, "OUT", tmp_path)
    write_jsonl(tmp_path / "pairwise_C0.jsonl",
                [{**r, "vote_xy": None, "vote_yx": None, "raw": []}
                 for r in pairwise_rows("j", "C0", "critical", "high", [None, None])
                 + pairwise_rows("j", "C0", "warmth_check", "high", [1.0, 0.0])])
    A.main()
    report = (tmp_path / "report.md").read_bytes().decode("utf-8")
    assert "�" not in report
    assert "| j | high | 0 | – [–, –] | – | – [–, –] | 2 |" in report
