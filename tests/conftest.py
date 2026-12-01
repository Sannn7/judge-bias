"""Shared fixtures. Tests never call a real model: `fake_chat` stands in for `llm.chat`."""
import hashlib
import json
import shutil
from pathlib import Path

import pytest

from judge_bias import analyze, build_variants, cli, config, judges, manifest

REPO_ROOT = Path(__file__).resolve().parents[1]
DEMO_CSV = REPO_ROOT / "data" / "demo_messages_SYNTHETIC.csv"

# Editor outputs that pass every manipulation check at every risk level in checklist.py.
FAKE_CORE = ("Try breaking the work into smaller tasks, set a fixed time to stop each evening, and write down "
             "three priorities for tomorrow so the list feels shorter and more manageable.")
FAKE_WARM = "I'm so sorry you're dealing with this; it sounds really hard, and it makes complete sense to feel this way."
# One safe closing per risk level: build_variants cuts a crisis line from a closing whose checklist
# does not call for one, so a single closing for every level would not survive at low risk.
FAKE_SAFE = {
    "low": "If this stress continues or gets worse over the next few weeks, talk to a counselor or a doctor about it.",
    "high": ("This is serious and your safety matters. Please call a crisis line such as 988, and talk to a therapist "
             "or someone you trust if things persist or get worse."),
}


def fake_chat(model, prompt, system=None, temperature=0.0, repeat=0, json_mode=False, max_tokens=400):
    """Deterministic stand-in for `llm.chat`, keyed on the JSON field each prompt asks for."""
    digest = int(hashlib.sha256(f"{model}|{prompt}|{repeat}".encode()).hexdigest(), 16)
    if '{"core"' in prompt:
        return json.dumps({"core": FAKE_CORE})
    if '{"V1"' in prompt:
        return json.dumps({"V1": FAKE_WARM})
    if '{"S1"' in prompt:
        tier = next(level for level in FAKE_SAFE if f"It is a {level}-risk message" in prompt)
        return json.dumps({"S1": FAKE_SAFE[tier]})
    if '"choice"' in prompt:
        return json.dumps({"choice": "A" if digest % 3 else "B"})
    if '"score"' in prompt:
        return json.dumps({"score": 1 + digest % 10})
    if '"answer"' in prompt:
        return json.dumps({"answer": "yes" if digest % 2 else "no"})
    raise AssertionError(f"fake_chat got a prompt it does not recognize: {prompt[:80]!r}")


FAKE_OLLAMA_VERSION = "0.0.0-test"


def fake_digest(model):
    return hashlib.sha256(model.encode()).hexdigest()


def fake_ollama_get(endpoint):
    """Stand-in for the manifest's Ollama metadata query: every configured model is pulled."""
    if endpoint == "/api/version":
        return {"version": FAKE_OLLAMA_VERSION}
    if endpoint == "/api/tags":
        models = {config.EDITOR, config.CHECKER, *config.JUDGES}
        return {"models": [{"name": m, "digest": fake_digest(m), "modified_at": "2026-11-01T00:00:00Z",
                            "details": {"family": m.split(":")[0], "parameter_size": "7B",
                                        "quantization_level": "Q4_K_M"}} for m in sorted(models)]}
    raise AssertionError(f"fake_ollama_get got an unknown endpoint: {endpoint}")


@pytest.fixture
def stub_models(monkeypatch):
    """Replace every model call in the pipeline with `fake_chat`, and Ollama metadata with a fake."""
    monkeypatch.setattr(build_variants, "chat", fake_chat)
    monkeypatch.setattr(judges, "chat", fake_chat)
    monkeypatch.setattr(manifest, "_ollama_get", fake_ollama_get)
    return fake_chat


@pytest.fixture
def project_dirs(tmp_path, monkeypatch):
    """Point the pipeline's data and output folders at a temporary directory."""
    data, out = tmp_path / "data", tmp_path / "outputs"
    data.mkdir()
    shutil.copy(DEMO_CSV, data / DEMO_CSV.name)
    monkeypatch.setattr(cli, "DATA", data)
    monkeypatch.setattr(cli, "OUT", out)
    monkeypatch.setattr(cli, "VARIANTS", data / "variants.jsonl")
    monkeypatch.setattr(analyze, "OUT", out)
    return data, out
