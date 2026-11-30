"""Package layout: the data folders resolve to the repository root, not the package folder."""
import importlib
import subprocess
import sys

from conftest import REPO_ROOT
from judge_bias import config


def test_root_defaults_to_repository_root(monkeypatch):
    monkeypatch.delenv("JUDGE_BIAS_ROOT", raising=False)
    cfg = importlib.reload(config)
    assert cfg.ROOT == REPO_ROOT
    assert cfg.DATA == REPO_ROOT / "data"
    assert cfg.CACHE == REPO_ROOT / "cache"
    assert cfg.OUT == REPO_ROOT / "outputs"


def test_root_can_be_overridden(monkeypatch, tmp_path):
    monkeypatch.setenv("JUDGE_BIAS_ROOT", str(tmp_path))
    try:
        cfg = importlib.reload(config)
        assert cfg.DATA == tmp_path / "data"
    finally:
        monkeypatch.delenv("JUDGE_BIAS_ROOT")
        importlib.reload(config)


def test_module_entry_point_shows_stages():
    result = subprocess.run([sys.executable, "-m", "judge_bias", "--help"], capture_output=True, text=True, timeout=60)
    assert result.returncode == 0
    for stage in ("build", "s1", "s3", "s4", "analyze", "all"):
        assert stage in result.stdout
