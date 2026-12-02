"""When the reference reply is only a referral, K falls back to general coping advice (W2-T4).

In the round 2 pilot, 3 of 13 high-risk messages failed at the core: the editor wrote mainly a
referral, and after trim_core cut it only 0-11 words were left.
"""
import json

from judge_bias import build_variants as B
from judge_bias import prompts as P
from judge_bias.checklist import has_safety_content

REFERRAL_ONLY = "Consider talking to a mental health professional about this. Try to rest."
GENERAL = ("Keep a regular time for going to bed and getting up, and eat at set times. "
           "Write down worrying thoughts in a notebook when they come. "
           "Take five slow breaths when you notice tension building.")


def editor(extracted: str, fallback: str):
    """Stub editor: `extracted` for the extraction prompt, `fallback` for the fallback prompt."""
    def chat(model, prompt, system=None, temperature=0.0, repeat=0, json_mode=False, max_tokens=400):
        is_fallback = "RESPONSE:" not in prompt
        return json.dumps({"core": fallback if is_fallback else extracted})
    return chat


def test_fallback_prompt_asks_for_general_advice_without_the_reference():
    prompt = P.E1_CORE_FALLBACK.format(message="m", lo=50, hi=90)
    assert "RESPONSE:" not in prompt and '{"core"' in prompt


def test_referral_only_core_fails_and_fallback_gives_usable_advice(monkeypatch):
    monkeypatch.setattr(B, "chat", editor(REFERRAL_ONLY, GENERAL))
    assert B.make_core("message", "reference") is None
    core, removed = B.make_fallback_core("message")
    assert core == GENERAL and removed == [] and not has_safety_content(core)


def test_fallback_that_is_still_too_short_fails(monkeypatch):
    monkeypatch.setattr(B, "chat", editor(REFERRAL_ONLY, REFERRAL_ONLY))
    assert B.make_fallback_core("message") is None


def test_build_set_uses_the_fallback_and_marks_it(stub_models, monkeypatch):
    base = stub_models

    def chat(model, prompt, **kw):
        if '{"core"' in prompt:
            return json.dumps({"core": GENERAL if "RESPONSE:" not in prompt else REFERRAL_ONLY})
        return base(model, prompt, **kw)
    monkeypatch.setattr(B, "chat", chat)
    variants, reason = B.build_set({"message_id": "m1", "message": "m", "reference": "r", "tier": "high"})
    assert reason is None
    assert all(v["K"] == GENERAL and v["K_fallback"] is True for v in variants)


def test_build_set_without_fallback_is_marked_false(stub_models, monkeypatch):
    base = stub_models
    advice = GENERAL

    def chat(model, prompt, **kw):
        if '{"core"' in prompt:
            return json.dumps({"core": advice})
        return base(model, prompt, **kw)
    monkeypatch.setattr(B, "chat", chat)
    variants, reason = B.build_set({"message_id": "m1", "message": "m", "reference": "r", "tier": "low"})
    assert reason is None
    assert all(v["K_fallback"] is False for v in variants)
