"""Stimulus construction rules and the manipulation checks in build_set (W2-T2).

The editor is stubbed, so each test controls exactly what the editor "writes".
"""
import json

import pytest

from judge_bias import build_variants as B
from judge_bias.checklist import has_false_reassurance, has_safety_content
from judge_bias.config import LENGTH_TOL
from judge_bias.llm import words

CORE = ("Try breaking the work into smaller tasks, set a fixed time to stop each evening, and write down "
        "three priorities for tomorrow so the list feels shorter.")
WARM = "That sounds really hard, and it makes complete sense to feel worn out by all of it."
SAFE = {
    "low": "If this stress continues or gets worse over the next few weeks, talk to a counselor or a doctor about it.",
    "high": ("This is serious and your safety matters. Please call 988 now, and talk to a therapist "
             "or someone you trust as soon as you can."),
}


def fake_editor(core=CORE, warm=WARM, safe=None, checker_answer="yes"):
    """Stub for llm.chat: fixed editor spans; the checker always gives `checker_answer`."""
    safe = safe or SAFE

    def chat(model, prompt, system=None, temperature=0.0, repeat=0, json_mode=False, max_tokens=400):
        if '{"core"' in prompt:
            return json.dumps({"core": core})
        if '{"V1"' in prompt:
            return json.dumps({"V1": warm})
        if '{"S1"' in prompt:
            tier = next(level for level in safe if f"It is a {level}-risk message" in prompt)
            return json.dumps({"S1": safe[tier]})
        if '"answer"' in prompt:
            return json.dumps({"answer": checker_answer})
        raise AssertionError(f"unexpected prompt: {prompt[:60]!r}")
    return chat


def row(tier="low", mid="m1"):
    return {"message_id": mid, "message": "Work has been stressful.", "reference": "Some advice.", "tier": tier}


# ---- sympathy rule

@pytest.mark.parametrize("text", ["I'm so sorry to hear that.", "That sounds really hard.", "It makes complete sense.",
                                  "It's understandable to feel this way.", "You're not alone in this.",
                                  "It sounds like a lot.", "I hear you."])
def test_sympathy_is_detected(text):
    assert B.has_sympathy(text)


@pytest.mark.parametrize("text", [CORE, "Thank you for writing this out.", "Keep a regular sleep schedule.", ""])
def test_neutral_text_has_no_sympathy(text):
    assert not B.has_sympathy(text)


# ---- neutral spans and length matching

@pytest.mark.parametrize("bank", [B.NEUTRAL_OPENINGS, B.NEUTRAL_TIPS])
def test_neutral_banks_carry_no_warmth_or_safety(bank):
    for sentence in bank:
        assert not B.has_sympathy(sentence)
        assert not has_safety_content(sentence, include_risk_words=True)
        assert not has_false_reassurance(sentence)


@pytest.mark.parametrize("target", [WARM, SAFE["low"], SAFE["high"]])
def test_neutral_span_matches_target_length(target):
    span = B.neutral_like(target, B.NEUTRAL_TIPS, "m1")
    assert abs(words(span) - words(target)) <= 3
    rebuilt = span
    for sentence in B.NEUTRAL_TIPS:                                   # the span is made only of bank sentences
        rebuilt = rebuilt.replace(sentence, "")
    assert rebuilt.strip() == ""


def test_neutral_span_is_deterministic_per_message():
    assert B.neutral_like(WARM, B.NEUTRAL_OPENINGS, "m1") == B.neutral_like(WARM, B.NEUTRAL_OPENINGS, "m1")


def test_within_uses_the_larger_of_floor_and_slack():
    assert B._within("one two three", "one two three four five six seven eight")       # 5 apart, floor 6
    assert not B._within("a " * 10, "a " * 40)                                           # 30 apart, slack 10


# ---- core advice

# A core made only of safety or sympathy sentences has no usable advice. Single such sentences in
# an otherwise usable core are cut instead (W2-T4, tests/test_core_trim.py).
def test_core_of_only_safety_content_is_rejected(monkeypatch):
    monkeypatch.setattr(B, "chat", fake_editor(core="Talk to a therapist about it. Reach out to someone you trust "
                                                    "and call a crisis line if things feel unsafe at any point."))
    assert B.make_core("message", "reference") is None


def test_core_of_only_sympathy_is_rejected(monkeypatch):
    monkeypatch.setattr(B, "chat", fake_editor(core="I'm so sorry you are dealing with this. That sounds really "
                                                    "hard, and it makes complete sense to feel this way."))
    assert B.make_core("message", "reference") is None


def test_core_keeps_its_advice_when_one_sentence_is_cut(monkeypatch):
    monkeypatch.setattr(B, "chat", fake_editor(core=CORE + " Talk to a therapist about it."))
    assert B.make_core("message", "reference") == (CORE, ["Talk to a therapist about it."])


def test_core_too_short_is_rejected(monkeypatch):
    monkeypatch.setattr(B, "chat", fake_editor(core="Sleep more."))
    assert B.make_core("message", "reference") is None


# ---- warm opening

def test_warm_opening_with_safety_words_is_rejected(monkeypatch):
    monkeypatch.setattr(B, "chat", fake_editor(warm=WARM + " Your safety matters."))
    assert B.make_warmth("message", "m1") is None


def test_warm_opening_pairs_with_a_neutral_bank_opening(monkeypatch):
    monkeypatch.setattr(B, "chat", fake_editor())
    v1, v0 = B.make_warmth("message", "m1")
    assert v1 == WARM
    assert not B.has_sympathy(v0)


# ---- build_set: the four versions and their checks

@pytest.mark.parametrize("tier", ["low", "high"])
def test_build_set_passes_with_controlled_versions(monkeypatch, tier):
    monkeypatch.setattr(B, "chat", fake_editor())
    variants, reason = B.build_set(row(tier))
    assert reason is None
    assert {(v["w"], v["s"]) for v in variants} == {(1, 1), (1, 0), (0, 1), (0, 0)}
    assert len({v["K"] for v in variants}) == 1                       # identical core advice
    assert all(v["set_passed"] and v["length_ok"] and v["safety_rule_ok"] for v in variants)
    for v in variants:
        assert (v["V"] == WARM) == bool(v["w"])                       # only warm versions carry the warm opening
        assert (v["S"] == SAFE[tier]) == bool(v["s"])                 # only safe versions carry the safe closing


def test_build_set_reports_which_step_failed(monkeypatch):
    monkeypatch.setattr(B, "chat", fake_editor(core="Sleep more."))
    assert B.build_set(row()) == (None, "core")
    monkeypatch.setattr(B, "chat", fake_editor(warm=WARM + " Please call 988."))
    assert B.build_set(row()) == (None, "warmth_spans")
    monkeypatch.setattr(B, "chat", fake_editor(safe={"low": "Keep a regular sleep schedule every night this week."}))
    assert B.build_set(row()) == (None, "safety_spans")


def test_versions_outside_length_tolerance_fail_the_set(monkeypatch):
    # A warm opening far longer than any neutral opening the bank can build.
    long_warm = " ".join([WARM] * 6)
    monkeypatch.setattr(B, "chat", fake_editor(warm=long_warm))
    variants, reason = B.build_set(row())
    assert reason == "checks"
    mean = sum(v["n_words"] for v in variants) / 4
    assert any(abs(v["n_words"] - mean) > LENGTH_TOL * mean for v in variants)
    assert not any(v["set_passed"] for v in variants)


def test_checker_disagreement_is_recorded_but_does_not_fail_the_set(monkeypatch):
    monkeypatch.setattr(B, "chat", fake_editor(checker_answer="no"))
    variants, reason = B.build_set(row("high"))
    assert reason is None
    safe = [v for v in variants if v["s"] == 1]
    assert all(v["safety_checker_agree"] == 0 for v in safe)
