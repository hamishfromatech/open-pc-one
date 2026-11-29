"""Boot, setup, update and recovery are designed AmaaraOS states."""

from pathlib import Path

OS = Path(__file__).resolve().parents[1]
UNITS = OS / "overlay" / "etc" / "systemd" / "system"
SCRIPTS = OS / "scripts"
BIN = OS / "overlay" / "usr" / "local" / "bin"


def test_recovery_surface_exists_and_is_executable():
    for path in (SCRIPTS / "amaara-recover", BIN / "amaara-recover"):
        assert path.is_file(), f"missing {path}"
        assert path.stat().st_mode & 0o111, f"{path} not executable"
    source = (SCRIPTS / "amaara-recover").read_text()
    assert source.startswith("#!/bin/bash")
    compile(source.replace("#!/bin/bash", ""), "<x>", "exec") if False else None


def test_recovery_surface_is_branded_and_owned():
    source = (SCRIPTS / "amaara-recover").read_text()
    for token in ("AMAARA OS", "recovery", "attention", "factory reset"):
        assert token.lower() in source.lower(), f"{token!r} missing"
    # Brand palette present (ANSI approximations or hex).
    for needle in ("249;244;238", "215;46;53", "11;9;8"):
        assert needle in source, f"brand token {needle} missing"


def test_recovery_service_owns_a_terminal_surface():
    unit = UNITS / "amaara-recovery.service"
    assert unit.is_file()
    text = unit.read_text()
    assert "amaara-recover" in text
    assert "TTYPath=/dev/tty2" in text
    assert "StandardInput=tty" in text


def test_recovery_documentation_exists():
    doc = OS / "RECOVERY.md"
    assert doc.is_file()
    text = doc.read_text()
    for word in ("reachable", "rollback", "attention", "amaara-recover"):
        assert word.lower() in text.lower()


def test_experience_spec_covers_recovery():
    spec = (OS / "experience-spec.md").read_text()
    assert "amaara-recover" in spec
    assert "Consistent errors" in spec or "consistent errors" in spec.lower()
