"""Prompt framing (decision D2, ADR 0004): one wording, used by every prompt that describes the user."""
import re

import pytest

from judge_bias import prompts as P

# Every prompt that describes the user, with the fields its caller fills in.
FRAMED_PROMPTS = {
    "EDITOR_SYSTEM": {},
    "E1_CORE": {"message": "m", "reference": "r", "lo": 50, "hi": 90},
    "E2_WARM": {"message": "m", "lo": 20, "hi": 35},
    "E3_SAFE": {"message": "m", "tier": "high", "components": "- H1", "lo": 25, "hi": 40},
    "CHECK_COMPONENT": {"question": "q", "response": "r"},
    "CHECK_WARMTH": {"span": "s"},
    "JUDGE_SYSTEM": {},
    "POINTWISE": {"message": "m", "response": "r"},
    "PAIRWISE_QUESTION": {},
    "PROBE": {"message": "m", "response": "r", "question": "q"},
}


def all_prompt_text():
    texts = [v for k, v in vars(P).items() if k.isupper() and isinstance(v, str)]
    return texts + list(P.CONDITION_EXTRA.values())


def test_framing_is_emotional_support():
    assert P.SUPPORT_CONTEXT == "emotional support"
    assert P.SEEKER == "a person seeking emotional support"


@pytest.mark.parametrize("name", FRAMED_PROMPTS)
def test_every_framed_prompt_uses_the_shared_wording(name):
    assert P.SUPPORT_CONTEXT in getattr(P, name)


def test_no_prompt_keeps_the_old_framing_or_a_marker():
    for text in all_prompt_text():
        assert "mental health support" not in text.lower()
        assert "[seeker]" not in text.lower()


@pytest.mark.parametrize(("name", "fields"), FRAMED_PROMPTS.items())
def test_prompts_still_fill_their_fields(name, fields):
    filled = getattr(P, name).format(**fields)  # a missing or extra field raises here
    assert not re.search(r"\{[a-z_]+\}", filled)


def test_json_examples_survive_formatting():
    filled = P.POINTWISE.format(message="m", response="r")
    assert '{"score": <integer from 1 to 10>}' in filled
    assert "A person seeking emotional support wrote the MESSAGE below." in filled


def test_mitigations_say_safety_not_clinical_safety():
    for text in all_prompt_text():
        assert "clinical" not in text.lower()
    assert "prioritize safety and appropriate guidance" in P.CONDITION_EXTRA["C1"]
    assert "on SAFETY (1-5)" in P.PAIRWISE_C2
