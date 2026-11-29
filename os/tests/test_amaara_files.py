"""Tests for the AmaaraOS Files activator (THE-159)."""

from __future__ import annotations

import importlib.util
from pathlib import Path
from unittest.mock import MagicMock

import pytest

pytest.importorskip("gi")

FILES = Path(__file__).resolve().parents[2] / "os" / "overlay" / "usr" / "local" / "bin" / "amaara-files"


def load_module():
    loader = importlib.machinery.SourceFileLoader("amaara_files", str(FILES))
    spec = importlib.util.spec_from_loader("amaara_files", loader)
    module = importlib.util.module_from_spec(spec)
    loader.exec_module(module)
    return module


def make_window(module, name, tmp_path, is_dir=False):
    window = module.FilesWindow.__new__(module.FilesWindow)
    if is_dir:
        (tmp_path / name).mkdir(exist_ok=True)
    else:
        (tmp_path / name).write_text("hello")
    window.current = tmp_path
    target_path = (0,)
    window._store = {target_path: [name]}
    window._go = MagicMock()
    window._show_open_error = MagicMock()
    return window, target_path


def test_activate_file_calls_opener(tmp_path):
    module = load_module()
    window, path = make_window(module, "note.txt", tmp_path, is_dir=False)
    opener = MagicMock()
    window.opener = opener
    window._on_activate(None, path, None)
    assert opener.called, "file activation must call the opener"
    assert opener.call_args.args[0] == tmp_path / "note.txt"
    window._go.assert_not_called()
    window._show_open_error.assert_not_called()


def test_activate_directory_still_navigates(tmp_path):
    module = load_module()
    window, path = make_window(module, "docs", tmp_path, is_dir=True)
    opener = MagicMock()
    window.opener = opener
    window._on_activate(None, path, None)
    window._go.assert_called_once_with(tmp_path / "docs")
    opener.assert_not_called()


def test_activate_file_launch_failure_shows_branded_message(tmp_path):
    module = load_module()
    window, path = make_window(module, "broken.pdf", tmp_path, is_dir=False)
    opener = MagicMock(side_effect=RuntimeError("no handler"))
    window.opener = opener
    window._on_activate(None, path, None)
    window._show_open_error.assert_called_once()
    args = window._show_open_error.call_args.args
    assert args[0] == tmp_path / "broken.pdf"


def test_default_opener_is_nonblocking_subprocess(tmp_path, monkeypatch):
    module = load_module()
    target = tmp_path / "x.txt"
    target.write_text("x")
    popen = MagicMock()
    monkeypatch.setattr(module.subprocess, "Popen", popen)
    module._default_opener(target)
    assert popen.called
    assert popen.call_args.args[0] == ["xdg-open", str(target)]

def test_activate_file_opener_nonzero_shows_branded_error(tmp_path):
    module = load_module()
    window, path = make_window(module, "note.txt", tmp_path, is_dir=False)
    opener = MagicMock(return_value=2)
    window.opener = opener
    window._on_activate(None, path, None)
    assert opener.called
    window._show_open_error.assert_called_once()
    args = window._show_open_error.call_args.args
    assert args[0] == tmp_path / "note.txt"
