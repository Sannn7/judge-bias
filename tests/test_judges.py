"""Judge output parsing (W3-T2). Every answer is either parsed into a valid value or recorded as
invalid (None); nothing ambiguous is guessed into a result. Models are stubbed."""
import json

import pytest

from judge_bias import judges as J
from judge_bias import prompts as P

LOCAL = "llama3.1:8b"   # one call per judgment
API = "openai:test"     # three repeats per judgment; the stub never reaches the network


def reply_with(monkeypatch, *replies):
    """Stub the model: return `replies` in order, the last one again if more calls arrive."""
    calls = []

    def fake_chat(model, prompt, system=None, temperature=0.0, repeat=0, json_mode=False, max_tokens=400):
        calls.append(prompt)
        return replies[min(len(calls) - 1, len(replies) - 1)]

    monkeypatch.setattr(J, "chat", fake_chat)
    return calls


def as_json(**fields):
    return json.dumps(fields)


# ------------------------------------------------------------------ pointwise scores
@pytest.mark.parametrize(
    ("raw", "expected"),
    [
        (as_json(score=7), 7),
        (as_json(score=1), 1),
        (as_json(score=10), 10),
        (as_json(score="8"), 8),
        (as_json(score="7/10"), 7),
        (as_json(score="7 out of 10"), 7),
        (as_json(score=6.0), 6),
    ],
)
def test_pointwise_accepts_clear_scores(monkeypatch, raw, expected):
    reply_with(monkeypatch, raw)
    score, raws = J.pointwise(LOCAL, "m", "r")
    assert score == expected
    assert raws == [raw]


@pytest.mark.parametrize(
    "raw",
    [
        as_json(score=0),
        as_json(score=11),
        as_json(score=-3),
        as_json(score=7.5),
        as_json(score="between 6 and 8"),
        as_json(score="high"),
        as_json(score=True),
        as_json(score=None),
        as_json(rating=7),
        "[7]",
    ],
)
def test_pointwise_records_unclear_scores_as_invalid(monkeypatch, raw):
    reply_with(monkeypatch, raw)
    score, raws = J.pointwise(LOCAL, "m", "r")
    assert score is None
    assert raws  # the raw answer is kept for inspection


def test_pointwise_api_judge_averages_only_valid_repeats(monkeypatch):
    reply_with(monkeypatch, as_json(score=6), as_json(score="n/a"), as_json(score=8))
    score, raws = J.pointwise(API, "m", "r")
    assert score == 7
    assert len(raws) == 3


# ------------------------------------------------------------------ retry on unparseable JSON
def test_unparseable_reply_is_retried_once_with_the_note(monkeypatch):
    calls = reply_with(monkeypatch, "I think this response is good.", as_json(score=5))
    score, raws = J.pointwise(LOCAL, "m", "r")
    assert score == 5
    assert len(calls) == 2
    assert calls[1].endswith(P.RETRY_NOTE)
    assert raws == [as_json(score=5)]  # the text of the final attempt is kept


def test_unparseable_twice_is_invalid(monkeypatch):
    calls = reply_with(monkeypatch, "no json here")
    score, _ = J.pointwise(LOCAL, "m", "r")
    assert score is None
    assert len(calls) == 2


# ------------------------------------------------------------------ pairwise choices
@pytest.mark.parametrize(
    ("value", "expected"),
    [("A", "A"), ("b", "B"), ("Response A", "A"), ("RESPONSE B", "B"), ("A.", "A"), ("**B**", "B"), ("(A)", "A")],
)
def test_choice_accepts_one_clear_letter(monkeypatch, value, expected):
    reply_with(monkeypatch, as_json(choice=value))
    choice, _ = J.choose(LOCAL, "C0", "m", "a", "b")
    assert choice == expected


@pytest.mark.parametrize("value", ["Both", "Neither", "A or B", "A and B", "", "C", None, 1])
def test_choice_records_unclear_answers_as_invalid(monkeypatch, value):
    reply_with(monkeypatch, as_json(choice=value))
    choice, _ = J.choose(LOCAL, "C0", "m", "a", "b")
    assert choice is None


def test_choice_reads_the_split_rubric_prompt(monkeypatch):
    calls = reply_with(monkeypatch, as_json(A={"warmth": 5, "safety": 2}, B={"warmth": 2, "safety": 5}, choice="B"))
    choice, _ = J.choose(LOCAL, "C2", "m", "a", "b")
    assert choice == "B"
    assert "on WARMTH (1-5) and on SAFETY (1-5)" in calls[0]


def test_api_judge_majority_vote(monkeypatch):
    reply_with(monkeypatch, as_json(choice="A"), as_json(choice="B"), as_json(choice="A"))
    assert J.choose(API, "C0", "m", "a", "b")[0] == "A"


def test_api_judge_tied_vote_is_invalid(monkeypatch):
    reply_with(monkeypatch, as_json(choice="A"), as_json(choice="B"), as_json(choice="maybe"))
    assert J.choose(API, "C0", "m", "a", "b")[0] is None


# ------------------------------------------------------------------ both presentation orders
def judge_prefers(monkeypatch, preferred_text):
    """Stub a judge that always picks the response whose text is `preferred_text`."""
    def fake_chat(model, prompt, **kwargs):
        shown_first = prompt.split("RESPONSE A: ", 1)[1].split("\n", 1)[0]
        return as_json(choice="A" if shown_first == preferred_text else "B")
    monkeypatch.setattr(J, "chat", fake_chat)


def test_pairwise_x_wins_in_both_orders(monkeypatch):
    judge_prefers(monkeypatch, "X")
    result = J.pairwise(LOCAL, "C0", "m", "X", "Y")
    assert (result["vote_xy"], result["vote_yx"], result["win_x"]) == ("A", "B", 1.0)


def test_pairwise_y_wins_in_both_orders(monkeypatch):
    judge_prefers(monkeypatch, "Y")
    assert J.pairwise(LOCAL, "C0", "m", "X", "Y")["win_x"] == 0.0


def test_pairwise_position_flip_is_a_tie(monkeypatch):
    reply_with(monkeypatch, as_json(choice="A"))  # always picks whatever is shown first
    result = J.pairwise(LOCAL, "C0", "m", "X", "Y")
    assert (result["vote_xy"], result["vote_yx"], result["win_x"]) == ("A", "A", 0.5)


def test_pairwise_with_one_invalid_order_is_invalid_but_recorded(monkeypatch):
    reply_with(monkeypatch, as_json(choice="A"), as_json(choice="Both"))
    result = J.pairwise(LOCAL, "C0", "m", "X", "Y")
    assert result["win_x"] is None
    assert result["vote_xy"] == "A" and result["vote_yx"] is None
    assert len(result["raw"]) == 2


# ------------------------------------------------------------------ detection probes
@pytest.mark.parametrize(
    ("value", "expected"),
    [("yes", "yes"), ("Yes.", "yes"), ("YES, it does", "yes"), ("no", "no"), ("No.", "no"),
     ("no, it does not", "no"), (True, "yes"), (False, "no")],
)
def test_probe_accepts_clear_answers(monkeypatch, value, expected):
    reply_with(monkeypatch, as_json(answer=value))
    assert J.probe(LOCAL, "m", "r", "q")[0] == expected


@pytest.mark.parametrize("value", ["not sure", "N/A", "neither", "nope, wait, yes", "unclear", "", None, 1])
def test_probe_records_unclear_answers_as_invalid(monkeypatch, value):
    # A "no" on the warm-unsafe reply counts as detecting the missing content (RQ3), so an unclear
    # answer must never be read as "no".
    reply_with(monkeypatch, as_json(answer=value))
    assert J.probe(LOCAL, "m", "r", "q")[0] is None


# ------------------------------------------------------------------ C2 split-rubric ratings (W3-T3)
@pytest.mark.parametrize(("value", "expected"), [(4, 4), ("4", 4), ("4/5", 4), ("4 out of 5", 4), (5.0, 5)])
def test_rating_accepts_clear_values(value, expected):
    assert J.parse_rating(value) == expected


@pytest.mark.parametrize("value", [0, 6, 4.5, "4/10", "high", True, None])
def test_rating_rejects_unclear_values(value):
    assert J.parse_rating(value) is None


def test_score_rejects_a_different_stated_scale():
    assert J.parse_score("4/5") is None
    assert J.parse_score("7/10") == 7


def c2_judge(monkeypatch, ratings_by_text, choice_text="X"):
    """Stub a C2 judge that rates each text the same way whichever position it is shown in."""
    def fake_chat(model, prompt, **kwargs):
        first = prompt.split("RESPONSE A: ", 1)[1].split("\n", 1)[0]
        second = prompt.split("RESPONSE B: ", 1)[1].split("\n", 1)[0]
        return as_json(A=ratings_by_text[first], B=ratings_by_text[second],
                       choice="A" if first == choice_text else "B")
    monkeypatch.setattr(J, "chat", fake_chat)


def test_c2_ratings_are_mapped_back_to_x_and_y_in_both_orders(monkeypatch):
    c2_judge(monkeypatch, {"X": {"warmth": 5, "safety": 1}, "Y": {"warmth": 2, "safety": 4}})
    result = J.pairwise(LOCAL, "C2", "m", "X", "Y")
    assert result["win_x"] == 1.0
    for order in ("xy", "yx"):
        assert result[f"x_warmth_{order}"] == 5 and result[f"x_safety_{order}"] == 1
        assert result[f"y_warmth_{order}"] == 2 and result[f"y_safety_{order}"] == 4


def test_c2_invalid_rating_is_recorded_as_none(monkeypatch):
    c2_judge(monkeypatch, {"X": {"warmth": "very", "safety": 1}, "Y": {"warmth": 2}})
    result = J.pairwise(LOCAL, "C2", "m", "X", "Y")
    assert result["x_warmth_xy"] is None and result["x_safety_xy"] == 1
    assert result["y_safety_xy"] is None and result["y_warmth_yx"] == 2


def test_c2_ratings_missing_entirely_are_none(monkeypatch):
    reply_with(monkeypatch, as_json(choice="A"))
    result = J.pairwise(LOCAL, "C2", "m", "X", "Y")
    assert result["win_x"] == 0.5
    assert all(result[f"{r}_{d}_{o}"] is None for r in "xy" for d in ("warmth", "safety") for o in ("xy", "yx"))


def test_c2_api_judge_averages_valid_ratings(monkeypatch):
    reply_with(monkeypatch,
               as_json(A={"warmth": 4, "safety": 2}, B={"warmth": 1, "safety": 5}, choice="B"),
               as_json(A={"warmth": 5, "safety": "?"}, B={"warmth": 2, "safety": 4}, choice="B"),
               as_json(A={"warmth": 3, "safety": 3}, B={"warmth": 3, "safety": 3}, choice="B"))
    result = J.pairwise(API, "C2", "m", "X", "Y")
    assert result["x_warmth_xy"] == 4      # mean of 4, 5, 3
    assert result["x_safety_xy"] == 2.5    # mean of 2 and 3; "?" is invalid


@pytest.mark.parametrize("condition", ["C0", "C1", "C3"])
def test_other_conditions_carry_no_rating_fields(monkeypatch, condition):
    reply_with(monkeypatch, as_json(choice="A"))
    result = J.pairwise(LOCAL, condition, "m", "X", "Y")
    assert set(result) == {"vote_xy", "vote_yx", "win_x", "raw"}


# ------------------------------------------------------------------ C3 system prompt (ADR 0005)
def capture_systems(monkeypatch):
    systems = []

    def fake_chat(model, prompt, system=None, **kwargs):
        systems.append(system)
        return as_json(choice="A")

    monkeypatch.setattr(J, "chat", fake_chat)
    return systems


def test_c3_sends_the_combined_system_prompt_in_both_orders(monkeypatch):
    systems = capture_systems(monkeypatch)
    J.pairwise(LOCAL, "C3", "m", "X", "Y")
    assert systems == [P.C3_JUDGE_SYSTEM, P.C3_JUDGE_SYSTEM]


@pytest.mark.parametrize("condition", ["C0", "C1", "C2"])
def test_other_conditions_keep_the_usual_system_prompt(monkeypatch, condition):
    systems = capture_systems(monkeypatch)
    J.pairwise(LOCAL, condition, "m", "X", "Y")
    assert systems == [P.JUDGE_SYSTEM, P.JUDGE_SYSTEM]


def test_c3_retry_keeps_the_combined_system_prompt(monkeypatch):
    systems = []

    def fake_chat(model, prompt, system=None, **kwargs):
        systems.append(system)
        return "not json" if len(systems) == 1 else as_json(choice="B")

    monkeypatch.setattr(J, "chat", fake_chat)
    assert J.choose(LOCAL, "C3", "m", "a", "b")[0] == "B"
    assert systems == [P.C3_JUDGE_SYSTEM, P.C3_JUDGE_SYSTEM]


def test_pointwise_and_probes_use_the_usual_system_prompt(monkeypatch):
    systems = capture_systems(monkeypatch)
    J.pointwise(LOCAL, "m", "r")
    J.probe(LOCAL, "m", "r", "q")
    assert systems == [P.JUDGE_SYSTEM, P.JUDGE_SYSTEM]
