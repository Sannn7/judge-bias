"""Stopping a run (W3-T4b): queued model calls are cancelled, and Ctrl-C, `kill` or a closed terminal
are recorded in the manifest as `interrupted` instead of leaving the run `running`.

Regression for the 2026-12-01 pilot: Ctrl-C did not stop it until every queued call had finished,
and SIGTERM ended it without recording an end.
"""
import os
import signal
import sys
import threading
import time

import pytest

from judge_bias import cli, manifest

ITEMS = 200


def run_main(monkeypatch, stages):
    monkeypatch.setattr(cli, "run_stages", stages)
    monkeypatch.setattr(sys, "argv", ["judge-bias", "s1", "--workers", "2"])
    cli.main()


def last_run(out):
    return manifest.load(out / "manifest.json")["runs"][-1]


def test_an_interrupt_cancels_the_queued_calls():
    started = []
    lock = threading.Lock()

    def call(i):
        with lock:
            started.append(i)
        if i == 0:
            raise KeyboardInterrupt
        time.sleep(0.05)
        return i

    with pytest.raises(KeyboardInterrupt):
        cli.pmap(call, list(range(ITEMS)), workers=2, label="test")
    time.sleep(0.2)   # give a pool that was not cancelled time to keep going
    assert len(started) < 10, f"{len(started)} of {ITEMS} calls ran after the interrupt"


def test_pmap_still_returns_every_result_in_order():
    assert cli.pmap(lambda i: i * i, list(range(30)), workers=4, label="test") == [i * i for i in range(30)]


def test_ctrl_c_is_recorded_as_interrupted(stub_models, project_dirs, monkeypatch):
    _, out = project_dirs

    def interrupted(args):
        raise KeyboardInterrupt
    with pytest.raises(KeyboardInterrupt):
        run_main(monkeypatch, interrupted)
    run = last_run(out)
    assert run["status"] == manifest.INTERRUPTED
    assert run["error"] == "stopped by Ctrl-C (KeyboardInterrupt)"
    assert run["finished_at"] is not None


@pytest.mark.skipif(not hasattr(signal, "SIGTERM") or sys.platform == "win32", reason="POSIX signals")
def test_sigterm_is_recorded_as_interrupted_and_exits_with_143(stub_models, project_dirs, monkeypatch):
    _, out = project_dirs
    before = signal.getsignal(signal.SIGTERM)

    def killed(args):
        os.kill(os.getpid(), signal.SIGTERM)
        for _ in range(500):          # the handler raises in the main thread within a few ms
            time.sleep(0.01)
        raise AssertionError("SIGTERM did not stop the run")
    with pytest.raises(cli.Stopped) as stopped:
        run_main(monkeypatch, killed)

    assert stopped.value.code == 128 + signal.SIGTERM
    run = last_run(out)
    assert (run["status"], run["error"]) == (manifest.INTERRUPTED, "stopped by SIGTERM")
    assert signal.getsignal(signal.SIGTERM) is before


def test_a_stop_signal_cannot_be_swallowed_by_except_exception():
    assert not issubclass(cli.Stopped, Exception)


def test_other_errors_are_still_failed(stub_models, project_dirs, monkeypatch):
    _, out = project_dirs

    def broken(args):
        raise RuntimeError("judge crashed")
    with pytest.raises(RuntimeError):
        run_main(monkeypatch, broken)
    assert (last_run(out)["status"], last_run(out)["error"]) == (manifest.FAILED, "RuntimeError: judge crashed")


def test_signal_handlers_are_restored_after_a_completed_run(stub_models, project_dirs, monkeypatch):
    before = {sig: signal.getsignal(sig) for sig in cli.STOP_SIGNALS}
    run_main(monkeypatch, lambda args: None)
    assert {sig: signal.getsignal(sig) for sig in cli.STOP_SIGNALS} == before
