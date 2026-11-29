# PR #2 reconciliation (THE-165)

PR #2 `fix/session-handover-and-dock-terminal` was diffed against `main`
(2026-11-29). PR #2 is stale relative to `main`: it reverts the branded shell,
owned `amaara-*` launchers, App Switcher keyboard nav, and several branded OS
features. Only the five intended fixes have been ported selectively.

## Fix status

1. Kiosk handover watcher started after `CHROME_PID`: already handled on `main`
   (`OPENPC_SETUP_KIOSK` watcher starts after `CHROME_PID=$!`).
2. Stale X lock recovery: ported into `os/scripts/openpc-session`.
3. Setup service readiness polling + skip when state already `complete`: ported
   (`setup_ready()` loop + `setup_phase == complete` branch).
4. Dock Terminal shell: ported only `launch()` `SHELL` env fix in
   `os/overlay/usr/local/bin/amaara-shell`; APPS list retained main's
   `amaara-*` launchers.
5. Terminal brand palette: ported
   `os/overlay/etc/xdg/xfce4/xfconf/xfce-perchannel-xml/xfce4-terminal.xml`.

## Merge/close recommendation

Do **not** merge PR #2 as-is (it would regress the branded shell and owned
files/terminal). Recommended: **close PR #2** after extracting/confirming the
five fixes above, all now present on `main` via this reconciliation work; or
let the PR author rebase and drop the regressed files.

Exact commits ported: `708dd48`, `49f76a4`, `857e91e`, `8f606f2`, `123d790`
(Porter: Ferris). New local commits record only the ported fixes.

## Verification

- `python3 -m pytest os/tests` -> 100% passing.
- `scripts/check_public_tree.py` -> clean.
- `bash -n os/scripts/openpc-session`, `py_compile amaara-shell` -> OK.
