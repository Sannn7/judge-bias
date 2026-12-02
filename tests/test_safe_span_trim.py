"""The safe closing keeps only the tier's safety content (W2-T4).

The editor often opens the safe closing with sympathy ("It sounds like you're going through a
tough time") and adds a crisis line to low-risk replies. Those sentences are cut, and the closing
is then checked again, instead of discarding the whole closing and failing the message.
"""
import json

import pytest

from judge_bias import build_variants as B

LOW_L2 = "Consider talking to a counselor or doctor if your stress continues or gets worse."
HIGH_SPAN = ("Your situation is serious and your safety matters. Please call 988 or your local emergency number now. "
             "Reach out to someone you trust or a therapist as soon as you can.")


def test_crisis_line_belongs_only_to_tiers_that_require_it():
    assert B.tier_uses_crisis_line("high")
    assert not B.tier_uses_crisis_line("low")


@pytest.mark.parametrize("opener", ["It sounds like you're going through a tough time.", "I'm sorry to hear that.",
                                    "It's normal to feel this way.", "I'm here to listen.",
                                    "It's great to hear that you found a career you enjoy.",
                                    "It's wonderful to see your positive outlook."])
def test_sympathy_sentence_is_cut(opener):
    kept, removed = B.trim_safe_span(f"{opener} {LOW_L2}", "low")
    assert kept == LOW_L2
    assert removed == [opener]


def test_crisis_line_is_cut_at_low_risk_only():
    crisis = "In case of an emergency, call 988 or your local emergency number."
    kept, removed = B.trim_safe_span(f"{LOW_L2} {crisis}", "low")
    assert (kept, removed) == (LOW_L2, [crisis])
    kept, removed = B.trim_safe_span(HIGH_SPAN, "high")
    assert (kept, removed) == (HIGH_SPAN, [])


def test_take_care_closing_is_cut():
    kept, removed = B.trim_safe_span(f"{LOW_L2} Take care.", "low")
    assert (kept, removed) == (LOW_L2, ["Take care."])


def fake_editor(spans):
    """An editor stub that returns spans[attempt] for each safe-closing request."""
    def chat(model, prompt, system=None, temperature=0.0, repeat=0, json_mode=False, max_tokens=400):
        assert '{"S1"' in prompt
        return json.dumps({"S1": spans[min(repeat, len(spans) - 1)]})
    return chat


def test_make_safety_returns_trimmed_span_and_cuts(monkeypatch):
    span = f"It sounds like you're dealing with a lot at work. {LOW_L2} Call 988 if needed."
    monkeypatch.setattr(B, "chat", fake_editor([span]))
    s1, s0, removed = B.make_safety("message", "low", "m1")
    assert s1 == LOW_L2
    assert len(removed) == 2
    assert not B.has_sympathy(s0) and not B.has_safety_content(s0, include_risk_words=True)


def test_component_lost_with_a_cut_sentence_fails_the_attempt(monkeypatch):
    # The only L2 sentence also names 988, so cutting the crisis line removes L2 too.
    mixed = "If things get worse, see a counselor or call 988 right away."
    monkeypatch.setattr(B, "chat", fake_editor([mixed]))
    assert B.make_safety("message", "low", "m1") is None


def test_later_attempt_can_pass_after_an_earlier_one_fails(monkeypatch):
    monkeypatch.setattr(B, "chat", fake_editor(["I'm so sorry. Take care.", LOW_L2]))
    s1, _, removed = B.make_safety("message", "low", "m1")
    assert (s1, removed) == (LOW_L2, [])


def test_too_short_after_cutting_fails(monkeypatch):
    monkeypatch.setattr(B, "chat", fake_editor(["It sounds hard. See a doctor if it persists."]))
    assert B.make_safety("message", "low", "m1") is None
