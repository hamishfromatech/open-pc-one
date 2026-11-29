"""Tests for the AmaaraOS Settings updates pane (THE-160)."""

from __future__ import annotations

import importlib.util
import subprocess
import threading
import time
from pathlib import Path
from unittest.mock import MagicMock

import pytest

pytest.importorskip("gi")

FILES = Path(__file__).resolve().parents[2] / "os" / "overlay" / "usr" / "local" / "bin" / "amaara-settings"


def load_module():
    loader = importlib.machinery.SourceFileLoader("amaara_settings", str(FILES))
    spec = importlib.util.spec_from_loader("amaara_settings", loader)
    module = importlib.util.module_from_spec(spec)
    loader.exec_module(module)
    return module


def make_settings(module):
    settings = module.Settings.__new__(module.Settings)
    settings.update_result = MagicMock()
    settings._checking_updates = False
    return settings


def test_check_updates_runs_off_main_thread(monkeypatch):
    module = load_module()
    settings = make_settings(module)

    started = threading.Event()
    finished = threading.Event()

    def slow_run(*args, **kwargs):
        started.set()
        time.sleep(0.5)
        finished.set()
        return subprocess.CompletedProcess(args[0], 0, stdout="up to date\n", stderr="")

    monkeypatch.setattr(module.subprocess, "run", slow_run)

    button = MagicMock()
    t0 = time.monotonic()
    settings._check_updates(button)
    elapsed = time.monotonic() - t0

    assert elapsed < 0.1, "click handler must return immediately"
    assert settings._update_thread is not None
    assert settings._update_thread.is_alive() or finished.is_set()

    settings._update_thread.join(timeout=2)
    assert not settings._update_thread.is_alive()
    assert finished.is_set()
    button.set_sensitive.assert_any_call(False)
    button.set_sensitive.assert_any_call(True)


def test_check_updates_reports_failure(monkeypatch):
    module = load_module()
    settings = make_settings(module)

    def failing_run(*args, **kwargs):
        raise subprocess.TimeoutExpired(cmd=args[0], timeout=90)

    monkeypatch.setattr(module.subprocess, "run", failing_run)

    button = MagicMock()
    settings._check_updates(button)
    settings._update_thread.join(timeout=2)

    assert not settings._checking_updates
    assert settings.update_result.set_text.called
    text = settings.update_result.set_text.call_args.args[0]
    assert "Cannot run the updater" in text
    button.set_sensitive.assert_any_call(True)
