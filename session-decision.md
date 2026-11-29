# AmaaraOS session/window architecture decision

Status: decided (revised by board directive 2026-11-29). Owner: Ferris (Senior Rust Engineer). Parent: THE-150 AmaaraOS full branded OS experience. Issue: THE-152.

## 1. Framing

This is no longer a "keep XFCE vs rewrite the compositor" choice. Per the board (THE-152 wake) and the SPEC revision underway in THE-151:

- **"Keep XFCE and theme it" is an interim v1 migration step, not the final state.**
- **No v1 deferral** for chrome, Browser/Files/Terminal theming, boot splash, or recovery UX. Everything that defines the OS brand lands in v1.
- The deliverable here is a **v1 vs v2 plan** plus a **serious evaluation of an owned session/compositor path**, including the real cost of stripping stock xfwm titlebars, menus and Alt-Tab.

## 2. Recommendation (two-stage)

**v1 (shippable): stay on Xorg/XFCE plumbing, but remove every piece of stock chrome that touches the primary flow, owning the surfaces and the window switcher.** No compositor rewrite in v1; the risk is not worth it on the appliance and it would not unblock the brand work, which is a surface problem, not a compositing problem.

**v2 (target): migrate to an owned Wayland session** based on a wlroots compositor (Sway/wlroots or cage-style single-surface shell) + an owned shell via wlr-layer-shell. Rust/Smithay custom compositor is held as the **v3 contingency** if wlroots cannot meet the appliance's input/render needs, not as the v2 plan.

Rationale for the two-stage shape and the B-over-C call: see sections 4-6.

## 3. Evaluation matrix (v1 lens)

| Criterion | A - branded XFCE/xfwm (interim v1) | B - Wayland/wlroots + owned shell | C - Rust/Smithay compositor |
|---|---|---|---|
| Visible control over chrome | High after removing decorations (section 6.1) | Total | Total |
| Effort to ship v1 brand | Low-medium (surface work + theme removal) | High (session + input + render + driver matrix) | Very high (multi-week; would slip v1) |
| Risk to appliance | Low: Xorg path proven, recovery exists | Medium-high: compositor crash = no display on 6 W box | High: correctness of input/compositing/recovery |
| Driver / compatibility | None: Debian Xorg stack unchanged | Wayland driver matrix; proprietary/EGL paths | Same as B plus our own bugs |
| Recovery path | A/B slots + xfwm theme fallback + amaara-recover on TT2 | New failure modes | Same, worse |
| Testability | High: existing tests + VM/VNC | Medium: wlroots headless backends need new harness | Low initially; our own harness |
| Migration cost to next stage | Low: theme/XFCE assets disposable; surfaces already our binaries | N/A | N/A |

## 4. Why not B or C for v1

- The brand work is **surface**: top bar, dock, launcher, lock, switcher, settings, wallpaper, branded xfwm theme. None of it needs a compositor change. Doing B first would spend 6-10 engineer-weeks of risk and not improve any user-visible outcome v1 depends on.
- Chromium is the primary surface and its X11 path (kiosk -> agent desktop) is proven. Its Wayland path on this hardware is not. Staying on Xorg keeps one unknown off the critical path.
- Recovery matters more than ownership on a read-only-root appliance. The v1 path keeps A/B slots, three-try boot counter, amaara-recover on TT2, and systemd session restart.
- The / root is read-only and updates are A/B. A compositor crash loop that strands the display is a bricking risk; Xorg + xfwm has a known-good fallback (xfwm4 theme absent -> previous theme; session unit restart).

## 5. v2 target and why B over C

- Goal of v2: **zero stock chrome in the primary flow** and **no Xorg server**. Only B or C gets there; A's Xorg split always leaves some stock dependency.
- **Choose B (wlroots-based) for v2**, not C, because: wlroots absorbs the driver/protocol correctness tax; we still own the shell, key bindings and Alt-Tab; builds like sway/wlroots/cage already prove appliance-scale deployment; testability via wlroots's headless backend is better than building our own.
- **Hold C (Smithay custom) as a v3 contingency**, triggered only if wlroots fails a measured requirement (e.g., single-app kiosk mode under 200 MB RSS, touch/hid input matrix, or sub-100 ms first-frame on the appliance). Do not greenfield it otherwise.
- Migration trigger for v2: when (a) the v1 window switcher/titlebar stripping proves fragile on hardware, or (b) the brand surface needs effects the Xorg stack cannot provide. Record the date/trigger in this file when it fires.

## 6. Stock XFCE chrome removal in v1 - cost and plan (no compositor)

This is the hard requirement. Work items, with realistic effort (engineer-days) and risk. None are deferred to v2.

### 6.1 xfwm titlebars (decorations) - ~3-5 days

- Approach: keep xfwm4 as the window manager (for ICCCM/EWMH correctness and resize/move) but render **no titlebar**. Apply via the xfwm theme: set the titlebar height to 0 and empty button layout in themerc, plus lock xfconf button_layout to empty. If xfwm still paints a 1px grip or empty frame, fall back to disabling decorations per window at map time in amaara-shell by setting _MOTIF_WM_HINTS (MWM_DECOR_NONE) on managed client windows before they realise; amaara-shell already owns focus so it can do this.
- Cost is mostly verification on the appliance: Xvfb/VNC dev runs do not exercise the exact Xorg driver used on the box. Hardware QA item.
- No need to write a WM. The binding lever (owned shell enumerates windows, sets hints, draws its own title treatment as an overlay if desired) keeps us on Xorg.

### 6.2 Alt-Tab / window switcher - ~2-3 days

- Disable xfwm4's Alt-Tab binding in xfconf (map it to no-op) and implement the switcher in amaara-shell: an overlay listing top-level _NET_CLIENT_LIST windows with live previews? v1 ships a **text/icon list** (title + app icon + focus highlight), driven by _NET_CLIENT_LIST_STACKING, raised on Alt+Tab and closed on release. Preview thumbnails are v2.
- Cost is input handling: amaara-shell must grab Alt-Tab and release it. If grab fails, stock switcher leaks - test on hardware.
- Keyboard shortcuts already live in amaara-shell (Super+arrows, Super+W/F/D, workspace paging); extend that table.

### 6.3 Stock menus (desktop right-click, app menu, xfwm window menu) - ~1-2 days

- Disable desktop menu: xfdesktop config show_menu=false / disable right-click via xfconf on xfdesktop.
- Replace with amaara-shell context chrome where we own a surface; otherwise windows provide their own (Chromium/Thunar/terminal already have menus).
- Lock the root window so no stock menu appears on empty desktop click.
- Remove any panel/menu references from autostart (already asserted by test_shell.py).

### 6.4 Browser/Files/Terminal re-skin - in v1, themed (no rebrand) - ~3-5 days

- No longer deferred. Themed via GTK defaults + amaara icon/colour tokens and, for Chromium, command-line flags (--gtk-version, kiosk/fullscreen policy, homepage, user-agent stays stock). For Thunar/terminal: palette, font, icon theme locked via /etc/xdg defaults.
- What is **not** in v1: full Chromium internal rebrand (user-agent, embedded UI strings) - that stays an explicit v2 item because the effort (~2-3 weeks) is not justified by the brand value; the spec 2.7 table's "deferred" for Chromium rebranding is the one that stands, because it is a different axis (engineering cost vs. brand surface, not deferral of chrome).

### 6.5 Boot splash + recovery UX - in v1 (parallel, THE-151)

- Branded handoff from systemd to the session (no raw init output) - designed handoff, no Plymouth dependency required in v1.
- First-run setup (licence -> model -> network -> handover, keyboardless) with brand tokens and branded error states.
- amaara-recover owned terminal surface on TT2 is shipped (see os/RECOVERY.md).
- Failed-update + rollback deterministic shell with branded progress text in settings/setup.

## 7. v1 vs v2 responsibility split

**v1 (this repo, interim on Xorg):** Xvfb + xfwm4 (decorationless) + xfdesktop + xfsettingsd + session core, plus owned shell/switcher/settings/lock/notifications, branded wallpaper + frame (decorationless), themed Browser/Files/Terminal, boot/recovery UX owned, A/B root slots + recovery.

**v2 (owned Wayland session, Option B):** wlroots compositor + owned shell, no Xorg, no xfwm, no xfdesktop/right-click menus. Carried over unchanged from v1: amaara-shell UI, amaara-settings, brand tokens, app theming.

**v3 (contingency, Option C):** custom Rust/Smithay compositor - only if v2 fails a measured requirement.

## 8. Non-goals (held, do not expand silently)

- No custom compositor in v1 (Option A stays, even though it is interim).
- No Chromium internal rebrand in v1.
- No per-app window decoration beyond what section 6.1 mandates.
- No graphical login (autologin openpc, kiosk handover first).

## 9. Critical path (unchanged, extended)

1. Start session: Xvfb ready -> xfce4-session + xfwm4 (decorationless) + xfdesktop -> amaara-shell.
2. Open the four apps: Browser, Files, Terminal, Settings.
3. Focus/switch windows via bar, dock, and the new owned Alt-Tab switcher; Super+ shortcuts.
4. Recover: window-manager theme fallback, session unit restart, A/B slot boot counter + amaara-recover on TT2.

Prototype: os/prototype/run.sh + os/prototype/critical_path.py (extended in this revision to assert the decorationless/no-panel/owned-switcher surfaces).

## 10. Related artifacts

- os/scripts/openpc-session - session launcher.
- os/overlay/etc/xdg/xfce4/xfce4-session.rc - default session.
- os/brand/make-xfwm-theme.py, os/brand/make-wallpaper.py.
- os/tests/test_shell.py, test_theme.py, test_branding.py, and test_boot_recovery.py.
- os/RECOVERY.md, amaara-recover, amaara-recovery.service.
- Parent spec revision: THE-151 (os/experience-spec.md).
