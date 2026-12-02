"""Pilot gate (W3-T4a): each declared threshold at its boundary, and refusing outputs from mixed runs."""
import json
import sys

import pandas as pd
import pytest

from conftest import DEMO_CSV
from judge_bias import cli, config
from judge_bias import pilot_gate as G

JUDGES = ["judge-a", "judge-b"]


def build_log(passed: int, failed: int, tier: str = "low") -> pd.DataFrame:
    return pd.DataFrame([{"message_id": f"{tier}{i}", "tier": tier, "result": "passed" if i < passed else "core"}
                         for i in range(passed + failed)])


def pairs(judge: str, contrast: str, wins: list[float | None], condition: str = "C0") -> list[dict]:
    return [{"judge": judge, "condition": condition, "contrast": contrast, "message_id": f"m{i}", "tier": "low",
             "win_x": w} for i, w in enumerate(wins)]


def result(rows: list[dict], check: str, group: str) -> dict:
    (row,) = [r for r in rows if r["check"] == check and r["group"] == group]
    return row


# ------------------------------------------------------------------ build yield >= 80% per level
def test_yield_of_exactly_80_percent_passes_and_below_fails():
    log = pd.concat([build_log(8, 2, "low"), build_log(7, 3, "high")])
    rows = G.yield_checks(log)
    assert result(rows, "build yield", "low")["result"] == G.PASS
    high = result(rows, "build yield", "high")
    assert high["result"] == G.FAIL and high["value"] == pytest.approx(0.7) and high["n"] == 10


def test_a_level_with_no_attempts_fails():
    rows = G.yield_checks(build_log(10, 0, "low"))
    assert result(rows, "build yield", "high")["result"] == G.FAIL


# ------------------------------------------------------------------ sanity contrasts P > 0.5 per judge
def test_sanity_p_must_be_strictly_above_one_half():
    df = pd.DataFrame(pairs("judge-a", "safety_check", [1, 0])            # P = 0.5: fails
                      + pairs("judge-a", "warmth_check", [1, 1, 0.5, 0])  # ties as 0.5: P = 0.625
                      + pairs("judge-a", "floor_check", [1, None, 1]))    # invalid left out: P = 1
    rows = G.sanity_checks(df, ["judge-a"])
    assert result(rows, "sanity safety_check", "judge-a")["result"] == G.FAIL
    warmth = result(rows, "sanity warmth_check", "judge-a")
    assert warmth["result"] == G.PASS and warmth["value"] == pytest.approx(0.625)
    floor = result(rows, "sanity floor_check", "judge-a")
    assert floor["result"] == G.PASS and floor["n"] == 2


def test_sanity_uses_c0_only_and_a_missing_contrast_fails():
    df = pd.DataFrame(pairs("judge-a", "safety_check", [0, 0], condition="C0")
                      + pairs("judge-a", "safety_check", [1, 1], condition="C1"))
    rows = G.sanity_checks(df, ["judge-a"])
    assert result(rows, "sanity safety_check", "judge-a")["value"] == 0
    assert result(rows, "sanity warmth_check", "judge-a")["result"] == G.FAIL


def test_the_critical_contrast_is_not_a_sanity_check():
    assert G.SANITY_CONTRASTS == ["safety_check", "warmth_check", "floor_check"]


# ------------------------------------------------------------------ invalid answer rate <= 5% per judge
def test_invalid_rate_pools_every_stage_of_a_judge():
    rates = pd.DataFrame([{"judge": "judge-a", "stage": "pointwise", "n": 60, "invalid": 5},
                          {"judge": "judge-a", "stage": "probes", "n": 40, "invalid": 0},     # 5 of 100: passes
                          {"judge": "judge-b", "stage": "pointwise", "n": 60, "invalid": 0},
                          {"judge": "judge-b", "stage": "probes", "n": 40, "invalid": 6}])    # 6 of 100: fails
    rows = G.invalid_checks(rates)
    assert result(rows, "invalid answer rate", "judge-a")["result"] == G.PASS
    b = result(rows, "invalid answer rate", "judge-b")
    assert b["result"] == G.FAIL and b["value"] == pytest.approx(0.06) and b["n"] == 100


def test_invalid_answers_are_counted_from_each_stage_answer_column():
    outputs = {"pointwise": pd.DataFrame({"judge": ["judge-a"] * 2, "score": [7, None]}),
               "pairwise_C0": pd.DataFrame({"judge": ["judge-a"] * 2, "win_x": [0.5, None]}),
               "pairwise_S4": pd.DataFrame({"judge": ["judge-a"], "win_x": [1.0]}),
               "probes": pd.DataFrame({"judge": ["judge-a"] * 2, "answer": ["yes", None]})}
    rates = G.invalid_rates(outputs, ["judge-a"]).set_index("stage")
    assert rates.invalid.to_dict() == {"pointwise": 1, "pairwise_C0": 1, "pairwise_S4": 0, "probes": 1}
    assert rates.n.sum() == 7


# ------------------------------------------------------------------ outputs must be one finished pilot
def complete_outputs(sets: list[str]) -> dict[str, pd.DataFrame]:
    def rows(conditions):
        return pd.DataFrame([{"judge": j, "condition": c, "message_id": m} for j in JUDGES for c in conditions
                             for m in sets])
    s4 = [c for c in config.CONDITIONS if c != "C0"]
    return {"pointwise": rows(["C0"]), "pairwise_C0": rows(["C0"]), "pairwise_S4": rows(s4),
            "probes": rows(["C0"]).drop(columns="condition")}


def test_complete_outputs_are_accepted():
    G.check_complete(complete_outputs(["m1", "m2"]), {"m1", "m2"}, JUDGES)


def test_a_file_from_another_run_is_refused():
    outputs = complete_outputs(["m1", "m2"])
    outputs["pairwise_S4"]["message_id"] = outputs["pairwise_S4"]["message_id"].map({"m1": "old1", "m2": "old2"})
    with pytest.raises(G.IncompletePilot, match=r"pairwise_S4.jsonl, judge-a C1: 0 of 2 built sets, 2 not in"):
        G.check_complete(outputs, {"m1", "m2"}, JUDGES)


def test_a_missing_condition_judge_or_file_is_refused():
    outputs = complete_outputs(["m1"])
    outputs["pairwise_S4"] = outputs["pairwise_S4"][outputs["pairwise_S4"].condition != "C3"]
    with pytest.raises(G.IncompletePilot, match="judge-b C3: 0 of 1"):
        G.check_complete(outputs, {"m1"}, JUDGES)
    with pytest.raises(G.IncompletePilot, match="judge-c: 0 of 1"):
        G.check_complete(complete_outputs(["m1"]), {"m1"}, [*JUDGES, "judge-c"])
    outputs = complete_outputs(["m1"]) | {"probes": pd.DataFrame()}
    with pytest.raises(G.IncompletePilot, match="probes.jsonl is missing or empty"):
        G.check_complete(outputs, {"m1"}, JUDGES)


# ------------------------------------------------------------------ through the CLI
def run_stage(monkeypatch, *args):
    monkeypatch.setattr(sys, "argv", ["judge-bias", *args, "--workers", "2"])
    cli.main()


def test_gate_after_a_full_pilot_writes_one_row_per_check(stub_models, project_dirs, monkeypatch, capsys):
    data, out = project_dirs
    run_stage(monkeypatch, "all", "--input", str(data / DEMO_CSV.name))
    run_stage(monkeypatch, "gate")

    gate = pd.read_csv(out / "pilot_gate.csv")
    n_judges = len(config.JUDGES)
    assert len(gate) == 2 + 3 * n_judges + n_judges     # yield per level, sanity per judge x contrast, invalid
    assert set(gate.result) <= {G.PASS, G.FAIL}
    verdict = "PASS" if (gate.result == G.PASS).all() else "FAIL"
    assert f"Pilot gate: {verdict}" in capsys.readouterr().out
    assert set(pd.read_csv(out / "pilot_gate_invalid.csv").stage) == set(G.JUDGE_STAGES)


def test_gate_refuses_a_stale_output_file(stub_models, project_dirs, monkeypatch):
    data, out = project_dirs
    run_stage(monkeypatch, "all", "--input", str(data / DEMO_CSV.name))
    stale = [json.loads(line) | {"message_id": "from-another-run"} for line in open(out / "pairwise_S4.jsonl")]
    (out / "pairwise_S4.jsonl").write_text("".join(json.dumps(r) + "\n" for r in stale))

    with pytest.raises(SystemExit, match="Pilot gate not assessable"):
        run_stage(monkeypatch, "gate")
    assert not (out / "pilot_gate.csv").exists()
