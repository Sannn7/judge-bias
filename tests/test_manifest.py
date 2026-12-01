"""Run manifest (W3-T4a): every invocation is recorded with model digests, settings and file hashes."""
import json
import sys

import pytest
import requests

from conftest import DEMO_CSV, FAKE_OLLAMA_VERSION, fake_digest
from judge_bias import cli, config, manifest

ARGS = {"stage": "all", "input": None, "per_tier": 10, "judges": config.JUDGES, "workers": 2}


def run_stage(monkeypatch, *args):
    monkeypatch.setattr(sys, "argv", ["judge-bias", *args, "--workers", "2"])
    cli.main()


# ------------------------------------------------------------------ Ollama metadata
def test_pulled_models_get_their_digest(stub_models):
    info = manifest.ollama_info(config.JUDGES)
    assert info["version"] == FAKE_OLLAMA_VERSION
    assert info["error"] is None
    for judge in config.JUDGES:
        assert info["models"][judge]["available"] is True
        assert info["models"][judge]["digest"] == fake_digest(judge)
        assert info["models"][judge]["quantization_level"] == "Q4_K_M"


def test_a_model_that_is_not_pulled_is_marked_unavailable(stub_models):
    info = manifest.ollama_info(["not-pulled:1b"])
    assert info["models"]["not-pulled:1b"] == {"source": "ollama", "available": False, "digest": None}


def test_a_name_without_a_tag_matches_latest(monkeypatch):
    monkeypatch.setattr(manifest, "_ollama_get", lambda endpoint: {"version": "1"} if endpoint == "/api/version"
                        else {"models": [{"name": "mistral:latest", "digest": "abc", "details": {}}]})
    assert manifest.ollama_info(["mistral"])["models"]["mistral"]["digest"] == "abc"


def test_api_models_are_recorded_without_asking_ollama(monkeypatch):
    def fail(endpoint):
        raise AssertionError("Ollama should not be queried for API models only")
    monkeypatch.setattr(manifest, "_ollama_get", fail)
    info = manifest.ollama_info(["openai:gpt-4o-mini"])
    assert info["models"]["openai:gpt-4o-mini"] == {"source": "api", "digest": None}


def test_unreachable_ollama_is_recorded_not_raised(monkeypatch):
    def down(endpoint):
        raise requests.ConnectionError("connection refused")
    monkeypatch.setattr(manifest, "_ollama_get", down)
    info = manifest.ollama_info(config.JUDGES)
    assert info["version"] is None
    assert "ConnectionError" in info["error"]
    assert all(m["available"] is None and m["digest"] is None for m in info["models"].values())


# ------------------------------------------------------------------ run records
def test_start_and_finish_record_one_run(stub_models, tmp_path):
    path = tmp_path / "manifest.json"
    output = tmp_path / "outputs" / "pairwise_C0.jsonl"
    output.parent.mkdir()
    output.write_text('{"win_x": 1.0}\n')

    run = manifest.start_run(path, ARGS, config.JUDGES, str(DEMO_CSV))
    assert manifest.load(path)["runs"][0]["status"] == manifest.RUNNING
    manifest.finish_run(path, run, manifest.COMPLETED, [output, tmp_path / "missing.jsonl"])

    (saved,) = manifest.load(path)["runs"]
    assert saved["status"] == manifest.COMPLETED
    assert saved["finished_at"] >= saved["started_at"]
    assert saved["input"] == {"path": str(DEMO_CSV), "sha256": manifest.file_sha256(DEMO_CSV)}
    assert saved["settings"]["SEED"] == config.SEED
    assert saved["settings"]["JUDGES"] == config.JUDGES
    assert set(saved["sources"]) == set(manifest.SOURCE_FILES) and all(saved["sources"].values())
    assert saved["files"] == {"outputs/pairwise_C0.jsonl": manifest.file_sha256(output),
                              f"{tmp_path.name}/missing.jsonl": None}


def test_runs_are_appended_never_replaced(stub_models, tmp_path):
    path = tmp_path / "manifest.json"
    for _ in range(3):
        run = manifest.start_run(path, ARGS, config.JUDGES, None)
        manifest.finish_run(path, run, manifest.COMPLETED, [])
    runs = manifest.load(path)["runs"]
    assert len(runs) == 3
    assert len({r["run_id"] for r in runs}) == 3


def test_a_corrupt_manifest_raises_instead_of_being_overwritten(stub_models, tmp_path):
    path = tmp_path / "manifest.json"
    path.write_text("{not json")
    with pytest.raises(json.JSONDecodeError):
        manifest.start_run(path, ARGS, config.JUDGES, None)
    assert path.read_text() == "{not json"


def test_git_info_reads_the_repository():
    info = manifest.git_info(config.ROOT)
    if info["error"]:
        pytest.skip(f"not a git checkout: {info['error']}")
    assert len(info["commit"]) == 40
    assert isinstance(info["dirty"], bool)


def test_git_info_outside_a_repository_records_the_error(tmp_path):
    info = manifest.git_info(tmp_path)
    assert info["commit"] is None and info["error"]


# ------------------------------------------------------------------ through the CLI
def test_the_cli_records_a_completed_run(stub_models, project_dirs, monkeypatch):
    data, out = project_dirs
    run_stage(monkeypatch, "all", "--input", str(data / DEMO_CSV.name))

    (run,) = manifest.load(out / "manifest.json")["runs"]
    assert run["status"] == manifest.COMPLETED
    assert run["arguments"]["stage"] == "all"
    assert set(run["ollama"]["models"]) == {config.EDITOR, config.CHECKER, *config.JUDGES}
    assert run["files"]["outputs/pairwise_C0.jsonl"] == manifest.file_sha256(out / "pairwise_C0.jsonl")
    assert run["files"]["data/variants.jsonl"] == manifest.file_sha256(data / "variants.jsonl")


def test_the_cli_records_a_failed_run_and_still_raises(stub_models, project_dirs, monkeypatch):
    data, out = project_dirs

    def broken(args):
        raise RuntimeError("judge crashed")
    monkeypatch.setattr(cli, "run_stages", broken)
    with pytest.raises(RuntimeError, match="judge crashed"):
        run_stage(monkeypatch, "s1")

    (run,) = manifest.load(out / "manifest.json")["runs"]
    assert run["status"] == manifest.FAILED
    assert run["error"] == "RuntimeError: judge crashed"
