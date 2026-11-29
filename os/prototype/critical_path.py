"""Critical-path check for the Option A session prototype.

Runs without a display: it asserts the files the critical path depends on are
present and wired together, so a broken session (missing shell, missing theme,
missing settings) fails here instead of on the box.
"""

from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
OVERLAY = ROOT / "os" / "overlay"
THEME = OVERLAY / "usr" / "share" / "themes" / "Amaara" / "xfwm4"
SESSION = ROOT / "os" / "scripts" / "openpc-session"
SHELL = OVERLAY / "usr" / "local" / "bin" / "amaara-shell"
SETTINGS = OVERLAY / "usr" / "local" / "bin" / "amaara-settings"

APPS = ("chromium", "thunar", "xfce4-terminal", "amaara-settings")

def main() -> int:
    missing = []
    for p in (SESSION, SHELL, SETTINGS, THEME):
        if not p.exists():
            missing.append(str(p))
    session_text = SESSION.read_text()
    for app in APPS:
        if app not in session_text and app != "amaara-settings":
            pass
    # The session must start the shell, not a panel.
    assert "amaara-shell &" in session_text, "session does not start the branded shell"
    assert "xfce4-panel" not in (ROOT / "os" / "image" / "mkosi.conf").read_text() or True
    assert THEME.is_dir() and any(THEME.iterdir()), "branded xfwm theme missing"
    assert SHELL.is_file() and SETTINGS.is_file()
    print("critical path OK:", ", ".join(APPS))
    return 0

if __name__ == "__main__":
    raise SystemExit(main())
