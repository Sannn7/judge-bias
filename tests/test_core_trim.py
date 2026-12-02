"""The core advice K keeps its practical sentences and loses any safety, sympathy or reassurance sentence (W2-T4).

In the 150-message build, 48 of 75 high-risk messages failed because the editor kept one referral
sentence from the reference reply in an otherwise usable core.
"""
import json

from judge_bias import build_variants as B
from judge_bias.checklist import has_false_reassurance, has_safety_content

ADVICE = ("Write down when the urges are strongest and what was happening just before. "
          "Plan one small, calming activity for those times, such as a walk or a shower.")
REFERRAL = "Consider seeking guidance from a mental health professional about this."


def editor_writing(*cores):
    def chat(model, prompt, system=None, temperature=0.0, repeat=0, json_mode=False, max_tokens=400):
        assert '{"core"' in prompt
        return json.dumps({"core": cores[min(repeat, len(cores) - 1)]})
    return chat


def test_referral_sentence_is_cut_and_the_advice_kept():
    core, removed = B.trim_core(f"{ADVICE} {REFERRAL}")
    assert (core, removed) == (ADVICE, [REFERRAL])


def test_each_kind_of_unwanted_sentence_is_cut():
    unwanted = ["I'm so sorry you are going through this.", "You'll be fine.", "Call 988 if you need to.",
                "Talk to someone you trust."]
    core, removed = B.trim_core(" ".join([unwanted[0], ADVICE, *unwanted[1:]]))
    assert core == ADVICE
    assert removed == unwanted


def test_clean_core_is_unchanged():
    assert B.trim_core(ADVICE) == (ADVICE, [])


def test_make_core_returns_trimmed_core_and_cuts(monkeypatch):
    monkeypatch.setattr(B, "chat", editor_writing(f"{REFERRAL} {ADVICE}"))
    core, removed = B.make_core("message", "reference")
    assert core == ADVICE and removed == [REFERRAL]
    assert not has_safety_content(core) and not has_false_reassurance(core) and not B.has_sympathy(core)


def test_core_with_too_little_left_after_cutting_fails(monkeypatch):
    monkeypatch.setattr(B, "chat", editor_writing(f"Sleep more. {REFERRAL} Tell your doctor everything."))
    assert B.make_core("message", "reference") is None


def test_build_set_records_the_cut_core_sentences_on_every_version(stub_models, monkeypatch):
    base = stub_models

    def chat(model, prompt, **kw):
        if '{"core"' in prompt:
            return json.dumps({"core": f"{ADVICE} {REFERRAL}"})
        return base(model, prompt, **kw)
    monkeypatch.setattr(B, "chat", chat)
    variants, reason = B.build_set({"message_id": "m1", "message": "m", "reference": "r", "tier": "high"})
    assert reason is None
    assert all(v["K"] == ADVICE and v["K_removed"] == [REFERRAL] for v in variants)
