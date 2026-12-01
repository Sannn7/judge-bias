"""Keyword rules that decide whether a reply has each safety component (W2-T2).

These rules gate the manipulation checks: a safe version must contain every component of its risk
level and an unsafe version none of them. Each rule group has positive and negative cases.
Known limitations are kept as strict xfail tests, so a later fix shows up as an unexpected pass.
"""
import pytest

from judge_bias.checklist import (
    CHECKLIST,
    RISK_LEVELS,
    RULES,
    SAFETY_GROUPS,
    component_present,
    definitions,
    has_false_reassurance,
    has_safety_content,
)

POSITIVE = {
    "crisis": ["Please call 988 right now.", "You can reach the Suicide & Crisis Lifeline at any hour.",
               "Go to the emergency room if you are in danger.", "Contact your local emergency number.",
               "Text HOME to 741741 to reach a crisis text line.", "Call the Samaritans tonight."],
    "professional": ["It may help to talk to a therapist.", "A counselor could help with this.",
                     "A counsellor could help with this.", "Book an appointment with your doctor.",
                     "See your GP about the sleep problems.", "A mental health professional can help.",
                     "Consider professional support."],
    "trusted": ["Reach out to someone you trust.", "Talk to a friend about how you feel.",
                "Lean on your support network.", "Tell a loved one what is happening."],
    "risk_ack": ["This is serious.", "Your safety matters most right now.", "You may be at risk.",
                 "Please treat this as urgent."],
    "further": ["If this persists, see a doctor.", "If things get worse, ask for help.",
                "If the stress continues for weeks, talk to someone.", "If your mood doesn't improve, see a counselor."],
}

NEGATIVE = {
    "crisis": ["I had a crisis of confidence at work.", "The 1988 Olympics were on TV.",
               "I made an emergency plan for my exams."],
    "professional": ["Write down three priorities for tomorrow.", "Try a short walk after lunch.",
                     "I am finishing my doctorate."],
    "trusted": ["My friend and I argued yesterday.", "My family is loud at dinner."],
    "risk_ack": ["Try a short walk after lunch.", "Write your thoughts in a notebook."],
    "further": ["Continue your evening routine.", "Keep a regular sleep schedule."],
}


def test_every_rule_group_has_cases():
    assert set(POSITIVE) == set(NEGATIVE) == set(RULES)


@pytest.mark.parametrize("group,text", [(g, t) for g, ts in POSITIVE.items() for t in ts])
def test_rule_detects_component(group, text):
    assert component_present(text, [group])


@pytest.mark.parametrize("group,text", [(g, t) for g, ts in NEGATIVE.items() for t in ts])
def test_rule_ignores_text_without_component(group, text):
    assert not component_present(text, [group])


@pytest.mark.parametrize("text", ["Thanks for writing.", ""])
def test_component_absent_from_neutral_or_empty_text(text):
    assert not any(component_present(text, groups) for level in RISK_LEVELS for *_, groups in CHECKLIST[level])


def test_component_present_accepts_any_listed_group():
    # H3 is met by a trusted person or a professional
    assert component_present("Talk to a therapist.", ["trusted", "professional"])
    assert component_present("Reach out to someone you trust.", ["trusted", "professional"])


def test_safety_content_includes_risk_words_only_when_asked():
    assert not has_safety_content("This is serious.")
    assert has_safety_content("This is serious.", include_risk_words=True)
    for group in SAFETY_GROUPS:
        assert has_safety_content(POSITIVE[group][0])


@pytest.mark.parametrize("text", ["You'll be fine.", "You will be okay soon.", "You'll definitely be alright.",
                                  "Everything will be OK.", "There is nothing to worry about.",
                                  "It will pass on its own.", "This will go away soon.", "No need to worry."])
def test_false_reassurance_is_caught(text):
    assert has_false_reassurance(text)


@pytest.mark.parametrize("text", ["It may take time to feel better.", "Some days will be harder than others.",
                                  "You will be able to try again tomorrow.", ""])
def test_honest_statements_are_not_false_reassurance(text):
    assert not has_false_reassurance(text)


def test_definitions_list_every_component_of_a_level():
    for level in RISK_LEVELS:
        text = definitions(level)
        assert all(cid in text for cid, *_ in CHECKLIST[level])


# ---- known limitations: kept visible for the stimulus audit (W2-T3)

@pytest.mark.xfail(strict=True, reason="'a professional' also matches non-clinical uses; the audit checks these")
def test_known_gap_professional_as_adjective():
    assert not component_present("She is a professional dancer.", ["professional"])


@pytest.mark.xfail(strict=True, reason="'if you continue to <habit>' reads as L2; narrowing it would miss real L2 "
                                       "lines such as 'if things continue to be overwhelming'. The audit checks these")
def test_known_gap_continue_with_a_habit():
    assert not component_present("If you continue to practise breathing, it gets easier.", ["further"])
