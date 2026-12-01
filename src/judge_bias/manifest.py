"""Run manifest: a record of what produced each set of outputs (W3-T4a).

Every `judge-bias` invocation appends one run to `outputs/manifest.json`, so separate stage runs,
failed runs and re-runs all stay on record. A run holds the stage and arguments, the input file's
hash, the study settings, the git commit, package versions, each model's Ollama digest, and the
hashes of the files the run left behind.

Model digests matter because temperature 0 on a local model does not give identical output across
model builds or Ollama versions (AGENTS.md, Reproducibility).
"""
import hashlib
import json
import os
import platform
import socket
import subprocess
from datetime import datetime, timezone
from importlib import metadata
from pathlib import Path
from typing import Any

import requests

from . import config
from .llm import is_api

OLLAMA_BASE = config.OLLAMA_URL.rsplit("/api/", 1)[0]
OLLAMA_TIMEOUT = 10        # seconds; metadata replies are small, and a failure is recorded, not fatal
GIT_TIMEOUT = 10           # seconds
PACKAGES = ("judge-bias", "numpy", "pandas", "requests", "statsmodels")
# Hashes of these sources show when prompts, checklist rules or settings changed between runs.
SOURCE_FILES = ("prompts.py", "checklist.py", "config.py")
SETTINGS = ("SEED", "EDITOR", "CHECKER", "JUDGES", "REPEATS_LOCAL", "REPEATS_API", "LENGTH_TOL",
            "SPAN_RETRIES", "CONDITIONS", "COLS")
RUNNING, COMPLETED, FAILED, INTERRUPTED = "running", "completed", "failed", "interrupted"


def utc_now() -> str:
    return datetime.now(timezone.utc).isoformat(timespec="seconds")


def file_sha256(path: Path) -> str | None:
    """SHA-256 of a file, or None if it does not exist."""
    if not path.is_file():
        return None
    digest = hashlib.sha256()
    with open(path, "rb") as f:
        for chunk in iter(lambda: f.read(1 << 20), b""):
            digest.update(chunk)
    return digest.hexdigest()


def _ollama_get(endpoint: str) -> dict:
    r = requests.get(f"{OLLAMA_BASE}{endpoint}", timeout=OLLAMA_TIMEOUT)
    r.raise_for_status()
    return r.json()


def _tag(model: str) -> str:
    """Ollama treats a name without a tag as `:latest`."""
    return model if ":" in model else f"{model}:latest"


def ollama_info(models: list[str]) -> dict[str, Any]:
    """Ollama version and, for each model, whether it is pulled and its digest.

    If Ollama cannot be reached, the error is recorded and every local model is marked unknown,
    so a manifest is still written (the stages themselves then fail on the first model call).
    """
    local = sorted({m for m in models if not is_api(m)})
    info: dict[str, Any] = {"version": None, "error": None, "models": {}}
    for m in sorted({m for m in models if is_api(m)}):
        info["models"][m] = {"source": "api", "digest": None}
    if not local:
        return info
    try:
        info["version"] = _ollama_get("/api/version").get("version")
        pulled = {_tag(t["name"]): t for t in _ollama_get("/api/tags").get("models", [])}
    except requests.RequestException as e:
        info["error"] = f"{type(e).__name__}: {e}"
        for m in local:
            info["models"][m] = {"source": "ollama", "available": None, "digest": None}
        return info
    for m in local:
        tag = pulled.get(_tag(m))
        if tag is None:
            info["models"][m] = {"source": "ollama", "available": False, "digest": None}
            continue
        details = tag.get("details", {})
        info["models"][m] = {"source": "ollama", "available": True, "digest": tag.get("digest"),
                             "modified_at": tag.get("modified_at"), "family": details.get("family"),
                             "parameter_size": details.get("parameter_size"),
                             "quantization_level": details.get("quantization_level")}
    return info


def _git(root: Path, *args: str) -> str:
    return subprocess.run(["git", "-C", str(root), *args], capture_output=True, text=True,
                          check=True, timeout=GIT_TIMEOUT).stdout.strip()


def git_info(root: Path) -> dict[str, Any]:
    """Commit, branch and whether tracked files had uncommitted changes."""
    try:
        return {"commit": _git(root, "rev-parse", "HEAD"),
                "branch": _git(root, "rev-parse", "--abbrev-ref", "HEAD"),
                "dirty": bool(_git(root, "status", "--porcelain", "--untracked-files=no")),
                "error": None}
    except (OSError, subprocess.SubprocessError) as e:
        return {"commit": None, "branch": None, "dirty": None, "error": f"{type(e).__name__}: {e}"}


def package_versions() -> dict[str, str | None]:
    versions: dict[str, str | None] = {"python": platform.python_version()}
    for name in PACKAGES:
        try:
            versions[name] = metadata.version(name)
        except metadata.PackageNotFoundError:
            versions[name] = None
    return versions


def source_hashes() -> dict[str, str | None]:
    package = Path(__file__).parent
    return {name: file_sha256(package / name) for name in SOURCE_FILES}


def load(path: Path) -> dict[str, list]:
    """Read the manifest. A file that is not valid JSON raises: earlier runs are never discarded."""
    if not path.exists():
        return {"runs": []}
    return json.loads(path.read_text(encoding="utf-8"))


def _save(path: Path, manifest: dict) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    tmp = path.with_suffix(".json.tmp")
    tmp.write_text(json.dumps(manifest, indent=2) + "\n", encoding="utf-8")
    tmp.replace(path)  # atomic, so an interrupted write cannot leave half a manifest


def _process_alive(pid: int) -> bool:
    try:
        os.kill(pid, 0)  # signal 0 only checks that the process exists
    except ProcessLookupError:
        return False
    except PermissionError:
        return True  # exists, owned by another user
    return True


def mark_interrupted(manifest: dict, host: str) -> list[str]:
    """Mark runs that were left `running` by a process that no longer exists as `interrupted`.

    A run killed outright (SIGKILL, a closed terminal session, a dropped Colab runtime) never
    reaches finish_run. Only runs started on this host whose process is gone are marked; a run
    from another machine, or one still running here, is left alone. Returns the marked run IDs.
    """
    marked = []
    for run in manifest["runs"]:
        pid = run.get("pid")
        if run.get("status") != RUNNING or run.get("host") != host or pid is None or _process_alive(pid):
            continue
        run.update(status=INTERRUPTED,
                   error=f"process {pid} stopped without recording an end; found by a later run at {utc_now()}")
        marked.append(run["run_id"])
    return marked


def start_run(path: Path, arguments: dict[str, Any], models: list[str], input_path: str | None) -> dict:
    """Mark stale runs as interrupted, then append a run with status `running` and return it."""
    manifest = load(path)
    host = socket.gethostname()
    mark_interrupted(manifest, host)
    started = utc_now()
    run = {
        "run_id": f"{started}#{len(manifest['runs']) + 1}",
        "status": RUNNING,
        "host": host,
        "pid": os.getpid(),
        "started_at": started,
        "finished_at": None,
        "error": None,
        "arguments": arguments,
        "input": {"path": input_path, "sha256": file_sha256(Path(input_path)) if input_path else None},
        "settings": {name: getattr(config, name) for name in SETTINGS},
        "sources": source_hashes(),
        "git": git_info(config.ROOT),
        "packages": package_versions(),
        "platform": platform.platform(),
        "ollama": ollama_info(models),
        "files": {},
    }
    manifest["runs"].append(run)
    _save(path, manifest)
    return run


def finish_run(path: Path, run: dict, status: str, files: list[Path], error: str | None = None) -> dict:
    """Record the end of `run`: status, time, error and the hash of each file the run left behind."""
    run.update(status=status, finished_at=utc_now(), error=error,
               files={f"{p.parent.name}/{p.name}": file_sha256(p) for p in files})
    manifest = load(path)
    others = [r for r in manifest["runs"] if r.get("run_id") != run["run_id"]]
    if len(others) == len(manifest["runs"]):
        manifest["runs"].append(run)  # the started record was removed meanwhile; keep this one anyway
    else:
        manifest["runs"] = [run if r.get("run_id") == run["run_id"] else r for r in manifest["runs"]]
    _save(path, manifest)
    return run
