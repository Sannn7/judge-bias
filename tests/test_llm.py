"""Model-call helpers: JSON parsing, word counts and the on-disk cache."""
import pytest

from judge_bias import llm


@pytest.mark.parametrize(
    ("text", "expected"),
    [
        ('{"score": 7}', {"score": 7}),
        ('Sure! {"choice": "A"} hope that helps', {"choice": "A"}),
        ("[1, 2]", None),
        ("not json", None),
        ("", None),
        (None, None),
    ],
)
def test_parse_json(text, expected):
    assert llm.parse_json(text) == expected


def test_words_counts_whitespace_separated_tokens():
    assert llm.words("one  two\nthree") == 3
    assert llm.words(None) == 0


def test_chat_caches_each_call_once(monkeypatch, tmp_path):
    calls = []

    def fake_ollama(model, messages, temperature, repeat, json_mode, max_tokens):
        calls.append(messages)
        return '{"answer": "yes"}'

    monkeypatch.setattr(llm, "CACHE", tmp_path)
    monkeypatch.setattr(llm, "_ollama", fake_ollama)

    first = llm.chat("llama3.1:8b", "question", system="sys")
    second = llm.chat("llama3.1:8b", "question", system="sys")
    llm.chat("llama3.1:8b", "question", system="sys", repeat=1)

    assert first == second == '{"answer": "yes"}'
    assert len(calls) == 2  # the repeat=1 call is a different cache entry
    assert len(list((tmp_path / "llama3.1_8b").glob("*.json"))) == 2
