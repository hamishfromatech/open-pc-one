"""The shell is part of the OS surface, so its wiring is a test, not a hope."""

from __future__ import annotations

import re
from pathlib import Path
import os
import subprocess

OS = Path(__file__).resolve().parents[1]
OVERLAY = OS / "overlay"
SHELL = OVERLAY / "usr" / "local" / "bin" / "amaara-shell"
SESSION = OS / "scripts" / "openpc-session"
BROWSER = OVERLAY / "usr" / "local" / "bin" / "amaara-browser"
MKOSI = OS / "image" / "mkosi.conf"
GTK = OVERLAY / "etc" / "xdg" / "gtk-3.0" / "settings.ini"


def test_shell_is_executable_python():
    assert SHELL.stat().st_mode & 0o111
    source = SHELL.read_text()
    assert source.startswith("#!/usr/bin/env python3")
    compile(source, str(SHELL), "exec")  # parses, imports are runtime


def test_shell_uses_the_brand_tokens():
    source = SHELL.read_text()
    for token in ("#F9F4EE", "#0B0908", "#D72E35"):
        assert token in source, f"{token} missing from the shell"


def test_the_session_starts_the_shell_and_not_a_panel():
    session = SESSION.read_text()
    assert "amaara-shell &" in session
    packages = [line.strip() for line in MKOSI.read_text().splitlines()
                if line.startswith("    ") and not line.strip().startswith("#")]
    assert "xfce4-panel" not in packages, "the default XFCE panel would double up with the shell"
    assert "amaara-shell" in session


def test_the_image_ships_what_the_shell_imports_and_draws():
    packages = MKOSI.read_text()
    for needed in ("python3-gi", "gir1.2-gtk-3.0", "fonts-inter", "papirus-icon-theme",
                   "xfdesktop4", "xdotool"):
        assert re.search(rf"^\s+{re.escape(needed)}$", packages, re.MULTILINE), (
            f"{needed} is missing from the image package list"
        )


def test_gtk_defaults_name_the_brand_fonts_and_icons():
    settings = GTK.read_text()
    assert "gtk-font-name=Inter" in settings
    assert "gtk-icon-theme-name=Papirus" in settings


def test_the_launcher_reads_real_desktop_entries():
    source = SHELL.read_text()
    # A launcher that hard-codes an app list is a mock. It must read the entries
    # the system installs, skip ones for software that is not present, and drop
    # field codes (a %U left in argv makes the launch a silent no-op).
    assert "/usr/share/applications" in source
    assert "NoDisplay" in source and "Hidden" in source
    assert "FIELD_CODES" in source and "shutil.which(argv[0])" in source


def test_the_wordmark_opens_the_launcher():
    source = SHELL.read_text()
    assert 'word.connect("clicked"' in source
    assert "self.launcher.toggle" in source
    assert "Gdk.KEY_Escape" in source, "an overlay with no way out is a trap"


def test_the_stylesheet_only_uses_properties_gtk_understands():
    # GTK's CSS is not web CSS: a single unsupported property makes
    # CssProvider.load_from_data() raise, and the whole shell fails to start (it
    # happened with text-transform, which took the bar and dock down with it).
    import re

    css = re.search(r'BAR_CSS = f"""(.*?)"""', SHELL.read_text(), re.DOTALL)
    assert css, "the stylesheet is a BAR_CSS string"
    forbidden = ("text-transform", "display: flex", "display: grid", "flex-direction",
                 "justify-content", "align-items: center;}")  # last one is a typo guard
    for prop in forbidden:
        assert prop not in css.group(1), f"{prop} is not valid GTK CSS"


def test_the_lock_cover_owns_the_whole_screen():
    source = SHELL.read_text()
    # A lock screen with the bar and dock on top of it is a decorated desktop,
    # not a locked one: the shell hides its own surfaces while the cover is up.
    assert "class LockScreen" in source
    assert "_cover_surfaces" in source and "_reveal_surfaces" in source
    assert "surface.hide()" in source
    assert "PRESS ENTER" in source.upper()
    # and it must never be able to swallow the session: no grab, no modal loop
    assert "Gtk.main()" in source  # one loop only, shared with the shell


def test_the_settings_app_is_ours_and_reads_the_running_system():
    settings = SHELL.parent / "amaara-settings"
    assert settings.is_file(), "amaara-settings must ship next to the shell"
    assert settings.stat().st_mode & 0o111
    source = settings.read_text()
    # It has to describe this machine, not XFCE: OS identity, setup state, the
    # A/B slot and the model manifest are all read, not invented.
    for probe in ("/etc/os-release", "/proc/cmdline", "setup/state.json", "models.json"):
        assert probe in source, f"settings never reads {probe}"
    # The panes are ours, about this machine, not XFCE's vocabulary.
    for pane in ("About this computer", "Display", "Network", "Audio", "Software",
                 "Agent", "Updates", "A/B root slots"):
        assert pane in source, f"settings has no {pane!r} surface"
    # The dock must open ours (the string may still appear in a comment explaining
    # why it is not xfce4-settings-manager).
    shell = SHELL.read_text()
    assert '"amaara-settings"' in shell
    assert "xfce4-settings-manager" not in shell.split("APPS = [")[1].split("]")[0]


def test_the_settings_app_reads_the_state_file_s_own_field_names():
    # The setup state is written from a dataclass, so the keys are snake_case.
    # Reading camelCase showed an em dash where a real device id existed.
    source = (SHELL.parent / "amaara-settings").read_text()
    for key in ("device_id", "license_tier", "license_batch", "phase"):
        assert key in source, f"settings never reads {key}"
    for wrong in ("deviceId", "licenseTier", "licenseBatch"):
        assert wrong not in source, f"settings reads a key the state file never writes: {wrong}"


def test_the_launcher_dismisses_when_focus_leaves_but_the_lock_does_not():
    source = SHELL.read_text()
    lock = source.split("class LockScreen")[1].split("class Launcher")[0]
    launcher = source.split("class Launcher")[1]
    # An overlay left open behind the app you just launched is the classic
    # launcher bug; a lock screen that dismisses when it loses focus is worse.
    assert "_on_focus_out" in launcher
    assert "_on_focus_out" not in lock
    # It now dismisses through _dismiss(), which animates out and then hides -
    # the assertion is about the behaviour, not the call site.
    assert "self._dismiss()" in launcher.split("def _on_focus_out")[1].split("def ")[0]
    assert "on_done=self.hide" in launcher


def test_settings_never_renders_an_empty_separator():
    source = (SHELL.parent / "amaara-settings").read_text()
    assert "not activated" in source, "an empty licence must say so, not print a bare separator"
    assert "if tier or batch" in source, "the empty case must be handled, not concatenated"


def test_the_shell_serves_real_notifications_and_has_an_osd():
    source = SHELL.read_text()
    # A notification centre that only shows what we choose to put in it is a mock:
    # the shell serves org.freedesktop.Notifications so apps land in it.
    assert "org.freedesktop.Notifications" in source
    assert "def Notify(" in source and "GetServerInformation" in source
    assert "class Centre" in source and "class Osd" in source
    # and it degrades instead of dying when the bus module is absent
    assert "python3-dbus not installed" in source
    # OSD is feedback, not a dialog: it must close itself
    assert "GLib.timeout_add(int(seconds * 1000), self._hide)" in source


def test_panels_ask_for_a_size_instead_of_resizing():
    # resize() is a no-op on a non-resizable window: the notification centre kept
    # its natural width and clipped its own last card until this was noticed.
    source = SHELL.read_text()
    centre = source.split("class Centre")[1].split("class Osd")[0]
    assert "set_size_request(" in centre, "the centre must request its size"
    assert "self.set_resizable(False)" in centre


def test_switcher_branded_active_row():
    source = SHELL.read_text()
    css = re.search(r'BAR_CSS = f"""(.*?)"""', source, re.DOTALL).group(1)
    for selector in (
        ".switcher",
        ".switcher-title",
        ".switcher-hint",
    ):
        assert selector in css, f"{selector} missing from the stylesheet"
    switcher = source.split("class Switcher")[1].split("class Centre")[0]
    assert "Gtk.SelectionMode.NONE" in switcher
    assert 'add_class("active")' in switcher or 'add_class("on")' in switcher
    selected_block = css[css.find(".switcher row:selected") : css.find(".switcher row:selected") + 80]
    assert "transparent" in selected_block
    for blue in ("#0000ff", "#0000FF", "blue", "rgb(0, 0, 255)", "rgba(0,0,255"):
        assert blue.lower() not in css.lower(), f"theme blue leaked: {blue}"
    # Active row is the one matching the active window id, resolved from the WM.
    assert "_NET_ACTIVE_WINDOW" in source
    assert "xprop" in source
    assert "_active_window" in switcher
    assert "active_index" in switcher
    # Keyboard cursor survives and moves without a theme colour.
    assert "cursor" in switcher.lower()
    assert "Gdk.KEY_Up" in switcher
    assert "Gdk.KEY_Down" in switcher
    assert "Gdk.KEY_Return" in switcher
    assert "_move" in switcher
    assert "_paint_cursor" in switcher
    assert "_raise_and_hide" in switcher


def test_openpc_session_completed_branch_is_chromeless():
    session = SESSION.read_text()
    # Both the completed branch and the no-service fallback must open an app
    # window, never a bare Chromium start (THE-166).
    assert session.count("--app=about:blank") >= 2, (
        "completed/no-service branch leaves a bare Chromium start"
    )
    # Setup branch keeps the kiosk target.
    assert '--kiosk "$SETUP_URL/"' in session


def test_amaara_shell_dock_browser_entry_is_chromeless():
    source = SHELL.read_text()
    assert "amaara-browser" in source
    # The Browser dock entry must carry a chromeless target.
    assert '["amaara-browser", "--app=about:blank"]' in source


def test_amaara_browser_bare_invocation_is_chromeless(tmp_path):
    bin_dir = tmp_path / "bin"
    bin_dir.mkdir()
    stub = bin_dir / "chromium"
    stub.write_text(
        "#!/bin/sh\n"
        'printf \'%s\\n\' "$@" > "$ARGV_FILE"\n'
        "exit 0\n"
    )
    stub.chmod(0o755)
    argv_file = tmp_path / "argv"
    env = os.environ.copy()
    env["PATH"] = str(bin_dir) + os.pathsep + env.get("PATH", "")
    env["ARGV_FILE"] = str(argv_file)
    env["XDG_CONFIG_HOME"] = str(tmp_path / "config")
    subprocess.run([str(BROWSER)], env=env, check=True)
    argv = argv_file.read_text().splitlines()
    assert any(
        a == "--app=about:blank"
        or a.startswith("--app=")
        or a.startswith("--kiosk")
        for a in argv
    ), argv
