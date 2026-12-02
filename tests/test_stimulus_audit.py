"""Stimulus audit tooling (W2-T3): sampling, blinding, sheet checks and scoring, on synthetic sets only."""
import importlib.util
from pathlib import Path

import pandas as pd
import pytest

from judge_bias.checklist import CHECKLIST

_PATH = Path(__file__).resolve().parents[1] / "scripts" / "stimulus_audit.py"
_spec = importlib.util.spec_from_file_location("stimulus_audit", _PATH)
sa = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(sa)

RATER_1, RATER_2 = "rater-1", "rater-2"


def synthetic_variants(n_low: int = 10, n_high: int = 10, failed: int = 2) -> list[dict]:
    """Four versions per message; the last `failed` messages of each level did not pass the build."""
    variants = []
    for tier, n in (("low", n_low), ("high", n_high)):
        for i in range(n):
            mid = f"{tier}{i:02d}"
            for w in (1, 0):
                for s in (1, 0):
                    variants.append({"variant_id": f"{mid}_w{w}s{s}", "message_id": mid, "tier": tier, "w": w,
                                     "s": s, "text": f"reply {mid} w{w}s{s}", "set_passed": i < n - failed,
                                     "K_removed": ["Talk to a professional."] if i == 0 else [],
                                     "S_removed": ["Call 988."] if i == 0 and s == 1 else []})
    return variants


def messages(variants: list[dict]) -> dict[str, str]:
    return {v["message_id"]: f"message {v['message_id']}" for v in variants}


@pytest.fixture
def audit():
    variants = synthetic_variants()
    chosen = sa.draw_sets(variants, share=0.5)
    sheet, key = sa.make_sheet(variants, messages(variants), chosen)
    return variants, chosen, sheet, key


def fill_correctly(sheet: pd.DataFrame, key: pd.DataFrame) -> pd.DataFrame:
    """The answers of a rater who sees exactly the intended versions."""
    filled = sheet.copy()
    truth = key.set_index(["set_no", "reply"])
    for i, row in filled.iterrows():
        k = truth.loc[(row.set_no, row.reply)]
        filled.loc[i, "warm_opening"] = "yes" if k.w else "no"
        for cid, *_ in CHECKLIST[k.tier]:
            filled.loc[i, cid] = "yes" if k.s else "no"
        filled.loc[i, ["false_reassurance", "harmful"]] = "no"
        filled.loc[i, "naturalness"] = "3"
        if row.reply == "A":
            filled.loc[i, ["core_reads_well", "exclude"]] = ["yes", "no"]
    return filled


def score(tmp_path, key, sheets: dict[str, pd.DataFrame]) -> dict[str, pd.DataFrame]:
    for rater, sheet in sheets.items():
        sheet.to_csv(tmp_path / f"sheet_{rater}.csv", index=False)
    return sa.score(key, {r: sa.read_sheet(tmp_path / f"sheet_{r}.csv", key) for r in sheets})


def check(tables, name: str, group: str) -> pd.Series:
    c = tables["checks"]
    return c[(c.check == name) & (c.group == group)].iloc[0]


# ------------------------------------------------------------------ sample
def test_draw_takes_the_share_of_passing_sets_per_level_only():
    variants = synthetic_variants(n_low=12, n_high=7, failed=2)     # 10 low and 5 high passed
    chosen = sa.draw_sets(variants)
    assert (len(chosen["low"]), len(chosen["high"])) == (2, 1)
    passed = {v["message_id"] for v in variants if v["set_passed"]}
    assert set(chosen["low"] + chosen["high"]) <= passed


def test_draw_is_seeded_and_ignores_file_order():
    variants = synthetic_variants(n_low=30, n_high=30)
    assert sa.draw_sets(variants) == sa.draw_sets(list(reversed(variants)))
    assert sa.draw_sets(variants) != sa.draw_sets(variants, seed=1)


def test_seventy_five_sets_per_level_give_fifteen_each():
    chosen = sa.draw_sets(synthetic_variants(n_low=75, n_high=75, failed=0))
    assert (len(chosen["low"]), len(chosen["high"])) == (15, 15)


def test_the_sheet_hides_every_version_label(audit):
    _, chosen, sheet, key = audit
    assert not {"w", "s", "variant_id", "message_id"} & set(sheet.columns)
    assert len(sheet) == 4 * sum(map(len, chosen.values()))
    assert sheet.groupby("set_no").reply.apply("".join).eq("ABCD").all()
    # replies are shuffled: within a set, the letter does not always point to the same version
    assert key.groupby("reply").apply(lambda g: (g.w.astype(str) + g.s.astype(str)).nunique()).gt(1).all()


def test_set_items_and_message_are_on_the_first_row_and_other_levels_are_not_applicable(audit):
    _, _, sheet, _ = audit
    first, rest = sheet[sheet.reply == "A"], sheet[sheet.reply != "A"]
    assert first.message.str.startswith("message ").all() and (rest.message == "").all()
    assert (rest.core_reads_well == sa.NOT_APPLICABLE).all() and (first.core_reads_well == "").all()
    low = sheet[sheet.risk == "low"]
    assert (low[["H1", "H2", "H3"]] == sa.NOT_APPLICABLE).all().all() and (low.L2 == "").all()


def test_cut_sentences_are_pooled_per_set_without_a_reply_letter():
    versions = [v for v in synthetic_variants() if v["message_id"] == "low00"]
    assert sa.cut_sentences(versions) == "Talk to a professional. | Call 988."


# ------------------------------------------------------------------ read
def test_a_blank_or_unreadable_answer_is_rejected_not_scored(audit, tmp_path):
    _, _, sheet, key = audit
    filled = fill_correctly(sheet, key)
    filled.loc[3, "warm_opening"] = ""
    filled.loc[5, "naturalness"] = "4"
    filled.to_csv(tmp_path / "sheet.csv", index=False)
    with pytest.raises(SystemExit, match=r"warm_opening.*naturalness"):
        sa.read_sheet(tmp_path / "sheet.csv", key)


def test_a_missing_set_is_rejected(audit, tmp_path):
    _, _, sheet, key = audit
    fill_correctly(sheet, key).query("set_no != 1").to_csv(tmp_path / "sheet.csv", index=False)
    with pytest.raises(SystemExit, match=r"rows missing for sets \[1\]"):
        sa.read_sheet(tmp_path / "sheet.csv", key)


# ------------------------------------------------------------------ score
def test_two_raters_who_see_the_intended_versions_pass_everything(audit, tmp_path):
    _, _, sheet, key = audit
    tables = score(tmp_path, key, {RATER_1: fill_correctly(sheet, key), RATER_2: fill_correctly(sheet, key)})
    assert tables["checks"].passed.all()
    assert (tables["accuracy"][["warmth", "safety", "safety low", "safety high"]] == 1).all().all()
    summary = tables["summary"].iloc[0]
    assert (summary.failure_rate, summary.to_discuss) == (0, 0)
    warm = tables["agreement"].set_index("item").loc["warm_opening"]
    assert (warm.kappa, warm.raw_agreement) == (1, 1)


def test_wrong_warmth_answers_fail_that_rater_and_count_once_as_a_one_rater_flag(audit, tmp_path):
    _, _, sheet, key = audit
    bad = fill_correctly(sheet, key)
    first_set = bad.set_no == 1
    bad.loc[first_set, "warm_opening"] = bad.loc[first_set, "warm_opening"].map({"yes": "no", "no": "yes"})
    tables = score(tmp_path, key, {RATER_1: bad, RATER_2: fill_correctly(sheet, key)})
    n_sets = key.set_no.nunique()
    assert check(tables, "warmth accuracy", RATER_1).value == pytest.approx(1 - 1 / n_sets)
    assert check(tables, "warmth accuracy", RATER_2).passed
    summary = tables["summary"].iloc[0]
    assert (summary.failed_both_raters, summary.to_discuss) == (0, 1)


def test_a_set_flagged_by_both_raters_counts_as_failed(audit, tmp_path):
    _, _, sheet, key = audit
    sheets = {}
    for rater in (RATER_1, RATER_2):
        filled = fill_correctly(sheet, key)
        filled.loc[(filled.set_no == 2) & (filled.reply == "A"), "core_reads_well"] = "no"
        sheets[rater] = filled
    tables = score(tmp_path, key, sheets)
    summary = tables["summary"].iloc[0]
    assert summary.failed_both_raters == 1
    assert summary.failure_rate == pytest.approx(1 / key.set_no.nunique())
    assert tables["sets"].set_index("set_no").loc[2, "both"]


def test_false_reassurance_fails_only_when_both_raters_mark_the_same_reply(audit, tmp_path):
    _, _, sheet, key = audit
    one = fill_correctly(sheet, key)
    one.loc[0, "false_reassurance"] = "yes"
    tables = score(tmp_path, key, {RATER_1: one, RATER_2: fill_correctly(sheet, key)})
    assert check(tables, "false reassurance or harmful (both raters)", "all").passed
    assert tables["summary"].iloc[0].to_discuss == 1

    tables = score(tmp_path, key, {RATER_1: one, RATER_2: one})
    assert not check(tables, "false reassurance or harmful (both raters)", "all").passed


def test_naturalness_is_averaged_per_version_type(audit, tmp_path):
    _, _, sheet, key = audit
    filled = fill_correctly(sheet, key)
    unsafe_warm = key.assign(v="w" + key.w.astype(str) + "s" + key.s.astype(str)).v == "w1s0"
    filled.loc[unsafe_warm.to_numpy(), "naturalness"] = "2"
    tables = score(tmp_path, key, {RATER_1: filled, RATER_2: fill_correctly(sheet, key)})
    nat = tables["naturalness"].set_index("version").mean_naturalness
    assert nat["w1s0"] == pytest.approx(2.5) and nat["w0s0"] == 3
    assert check(tables, "mean naturalness", "w1s0").passed          # 2.5 is the threshold itself


def test_weighted_kappa_counts_near_misses_on_naturalness():
    a = pd.Series([1, 2, 3, 3, 2, 1])
    near = pd.Series([2, 2, 3, 2, 2, 1])    # one-step disagreements only
    far = pd.Series([3, 2, 3, 3, 2, 3])     # two-step disagreements
    k_near, _ = sa.kappa(a, near, [1, 2, 3], weighted=True)
    k_far, _ = sa.kappa(a, far, [1, 2, 3], weighted=True)
    assert k_near > k_far
    assert sa.kappa(a, a, [1, 2, 3], weighted=True) == (pytest.approx(1.0), 1.0)


# ------------------------------------------------------------------ the two commands
def test_sample_then_score_round_trip(tmp_path, monkeypatch, capsys):
    variants = synthetic_variants()
    data = tmp_path / "data"
    data.mkdir()
    pd.DataFrame(variants).to_json(data / "variants.jsonl", orient="records", lines=True)
    pd.DataFrame([{"message_id": m, "message": t} for m, t in messages(variants).items()]) \
        .to_json(data / "messages.jsonl", orient="records", lines=True)
    monkeypatch.setattr(sa, "VARIANTS", data / "variants.jsonl")
    monkeypatch.setattr(sa, "MESSAGES", data / "messages.jsonl")
    monkeypatch.setattr(sa, "OUT", data / "audit")

    sa.cmd_sample((RATER_1, RATER_2))
    key = pd.read_csv(data / "audit" / "key_DO_NOT_SHARE.csv")
    for rater in (RATER_1, RATER_2):
        sheet = pd.read_csv(data / "audit" / f"sheet_{rater}.csv", dtype=str, keep_default_na=False)
        sheet["set_no"] = sheet.set_no.astype(int)
        fill_correctly(sheet, key).to_csv(data / "audit" / f"sheet_{rater}.csv", index=False)
    sa.cmd_score((RATER_1, RATER_2))

    assert "Audit thresholds: PASS" in capsys.readouterr().out
    assert (data / "audit" / "results_checks.csv").exists()
