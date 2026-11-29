# AmaaraOS Experience Specification

Status: draft — ready for board review. Owner: Trinity (Junior Developer). Parent: THE-150.
Audit scope: read-only inspection of shipped OS surfaces + design-system contract. No implementation in this change.

## 1. Purpose and scope

This document turns the current themed-Linux surfaces into a single, board-reviewable experience specification for **AmaaraOS** (the OS shipped on Open-PC One). It is the implementation input for tickets that follow THE-150; every surface below has current evidence (file / commit / test) and a target-state note.

Out of scope: code changes, image rebuilds, remote mutations, new apps.

## 2. Current-state surface inventory

### 2.1 Boot, first run, handover
| Surface | Current state (evidence) | Target state |
|---|---|---|
| Kernel / systemd boot | standard Debian trixie boot, unit descriptions branded (`os/overlay/etc/systemd/system/*.service`) | Keep plumbing; no visual OEM splash in v1 (appliance is headless) |
| `/etc/os-release` | `ID=amaaraos`, `PRETTY_NAME`, `VENDOR_NAME`, `AMAARAOS_DEVICE` (`os/overlay/etc/os-release`) | Locked identity |
| `/etc/issue` serial banner | cream bg, ink text, how-to-get-in (`os/overlay/etc/issue`) | Unchanged |
| `amaara-version` | OS, slot, model, kernel in one screen (`os/overlay/usr/local/bin/amaara-version`) | Keep |
| First boot: welcome → software → installing → ready | built in `services/setup` (state `setup/state.json`) | Brand colours from tokens; no XFCE strings |
| Device id / license tier | read by settings (`device_id`, `license_tier`, `license_batch`, `phase`) | Unchanged |

### 2.2 Desktop shell
| Surface | Current state | Target state |
|---|---|---|
| Top bar (`amaara-shell`) | 30 px full-width cream bar, wordmark, focused app, net/vol/batt, clock; bar replaces xfce4-panel (`os/overlay/usr/local/bin/amaara-shell`) | Branded; replace xfwm titlebar separately (see 2.4) |
| Dock | 64 px bottom, centred, 4 apps (browser/files/terminal/settings), 44 px icons, running pip | Keep 4 apps; icon set must be ours (`/usr/share/amaara/icons`) |
| Wallpaper 1920×1080 | drawn by `os/brand/make-wallpaper.py`, DejaVu Serif Bold wordmark + crimson italic line on cream | Licensed brand face swaps via font list only |
| GTK defaults | `gtk-font-name=Inter`, `gtk-icon-theme-name=Papirus` (`os/overlay/etc/xdg/gtk-3.0/settings.ini`) | Locked |
| xfconf (desktop, WM prefs) | system file, locked theme via `<property name="theme" locked="*"/>` | Locked, no user override |
| Lock screen | full-screen cream cover, huge wordmark + crimson italic tagline, 96 px clock, date, "PRESS ENTER", no password by design | Keep; no password |

### 2.3 App launcher and search
| Surface | Current state | Target |
|---|---|---|
| Launcher (click wordmark) | drops in 120 ms, reads real `.desktop` entries, filters NoDisplay/Hidden, strips field codes, `shutil.which` check, Escape exits | Keep; brand styling from tokens |

### 2.4 Window chrome
| Surface | Current state | Target / decision |
|---|---|---|
| xfwm4 titlebar theme "Amaara" | frame parts on disk; hairline; traffic-light controls; **title text does not render** (open bug, BRAND.md) | **Replace candidate**: must resolve title-text bug or document as known; keep branded theme |
| `top-active.png`/`top-inactive.png` | added (frame part, not just titlebar edge) | keep |
| themerc keys + 4 button states | verified vs upstream | keep |

### 2.5 Apps (stock seams)
| Surface | Stock seam? | Decision |
|---|---|---|
| Browser | Chromium (`chromium --no-first-run`) | **Theme** — launch flags + GTK defaults; do not ship Chromium rebrand in v1 |
| Files | Thunar (`thunar`) | **Theme** — GTK defaults + icons; no replace in v1 |
| Terminal | xfce4-terminal | **Theme** — palette + font via gtk defaults |
| Settings | `amaara-settings` (ours) reading `/etc/os-release`, `/proc/cmdline`, `setup/state.json`, `models.json` | **Ours** — 7 panes: About, Display, Network, Audio, Software, Agent, Updates, A/B root slots |

### 2.6 Notifications, OSD, volume/brightness
| Surface | Current | Target |
|---|---|---|
| `org.freedesktop.Notifications` server | built; clock button opens centre | keep; visual tokens already match |
| Notification centre | slides 160 ms in / 120 ms out, cream card, unread badge in red | keep |
| OSD | rises 140 / falls 120 ms, near-black pill on cream | keep; only volume wired (no hotkey daemon on appliance) |

### 2.7 App switching / workspaces
| Surface | Current | Target |
|---|---|---|
| Window snapping / tiling | `Super`+arrows, `Super+W/F/D`, workspace paging configured | verify key bindings on hardware (E2E TBD) |
| Focus tracking in bar | `_focused_window()` via xdotool | keep |

### 2.8 Update / recovery
| Surface | Current | Target |
|---|---|---|
| `amaara-update` + `amaara-update.timer` (daily) | signed manifest, hash-while-write, hands to `ota-update`; refuses unsigned/bad-hash/short/wrong-root | keep; `AUTO_APPLY=no` default |
| Boot splash / handoff | systemd to openpc-session kiosk or desktop | designed handoff; no raw init output |
| First-run setup | licence → model → network → handover; keyboardless | brand tokens, branded error states |
| Update progress | available / downloading / verifying / applying / reboot | branded progress text in setup + settings |
| Failed update + rollback | three failed boots → previous slot | recovery shell owns TT2 |
| A/B root slots | `20-root-a.conf`, `30-root-b.conf`, three-try counter via systemd-boot | keep |
| Recovery / rollback | systemd-boot three-try → previous slot | **Replace (done)**: `amaara-recover` owned terminal surface on TT2 (`amaara-recovery.service`); see `os/RECOVERY.md` |
| Consistent errors | no network, missing model, full disk, service failure, attention flag | single `/run/openpc/attention` signal; branded messages |

### 2.9 Error and empty states
| Surface | Current |
|---|---|
| Empty notification list | "empty" muted line |
| Missing dock icon | falls back to theme icon, never blank square |
| Missing binary in launcher | entry dropped (`shutil.which` check) |
| OS/NOT a Debian root | refused by version comparison |
| Missing xfwm part | xfwm4 silent fallback to previous theme (known trap) |

## 3. Design tokens

Source of truth: `os/BRAND.md` (palette, type, geometry, motion). Reproduced here condensed.

### Colour
| Token | Hex | Use |
|---|---|---|
| Cream | `#F9F4EE` | desktop, bar, dock, wallpaper ground |
| Cream shade | `#EFE4DB` | pinstripe / subtle separators |
| Cream solid | `#FFFDF9` | notification cards |
| Ink | `#0B0908` | wordmark, primary text |
| Muted | `#6E6058` | secondary text |
| Amaara Red | `#D72E35` | accent rules, line, alert, unread badge, link focus ring |
| Deep Red | `#A8202A` | pressed/hover, "needs attention" LED |
| Hairline | `#E4D6CA` @ 1 px | every divider — never shadow-heavy border |
| OSD bg | `#0B0908` @ 0.88 | OSD pill |

### Type
| Role | Face | Size / weight |
|---|---|---|
| Wordmark (shell) | DejaVu Serif Bold | 13 px |
| Wordmark (setup/lock) | DejaVu Serif Bold | 38–74 px |
| Headline | DejaVu Serif Bold + crimson italic accent | 30–44 px / lh 1.08 / tracking −2% |
| Tagline | DejaVu Serif Italic, red | 26 px |
| UI text | Inter | 15 px / lh 1.5 |
| Meta, keys, clocks | Inter 12 px or monospace | letterspaced 0.1–0.24 em when uppercase |
| OSD label | (cream) | 13.5 px |

Rule: serif/crimson-italic pairing is the only decoration; everything else quiet.

### Spacing / geometry
| Token | Value |
|---|---|
| Radius control | 11 px |
| Radius card | 14–16 px |
| Radius dock | 20 px |
| Radius launcher | 18 px |
| Radius OSD | 14 px |
| Hairline | 1 px `#E4D6CA` |
| Elevation | `0 12px 32px -18px rgba(11,9,8,.18)` — one card level, nothing deeper |
| Top bar | 30 px tall, full width |
| Dock | 64 px tall, bottom 10 px, centred |
| Dock icons | 44 px |
| Accent rule thickness | 6 px at 1920 wide minimum; never a fill behind body text |

### Motion
| Surface | In | Out | Easing |
|---|---|---|---|
| Launcher | 120 ms | — | ease-out, translateY |
| Notification centre | 160 ms slide-in | 120 ms slide-out | ease-out |
| OSD | 140 ms rise | 120 ms fall | ease-out |
| Lock cover | 200 ms fade | — | opacity |

Rule: 120–160 ms (200 for lock fade), ease-out, transform/opacity only, no parallax/bounce/autoplay. Implemented via window geometry + opacity so it degrades without a compositor.

### Icon rules
- Dock uses `/usr/share/amaara/icons/*.svg` first (browser/files/terminal/settings); fall back to Papirus/Papirus-Dark, then neutral `application-x-executable`. Never a blank square.
- GTK icon theme: Papirus. Theme lock prevents user override.
- Status tray icons use stock names resolved via theme (net/vol/batt labels are text for v1).
### Typography plan (licensed brand face)
- Current: DejaVu Serif Bold/Italic is an interim stand-in only; licensed brand face must be packaged and used for the wordmark, headline, and tagline.
- Plan: acquire/pair the licensed high-contrast display serif + crimson italic face, package as a font package in the image (mkosi package list), update font names in `os/brand/make-wallpaper.py`, `BAR_CSS`, and xfwm title_font, then regenerate wallpaper/theme.
- Cost/effort: licence fee TBD (quote needed), plus font packaging and re-measuring title text rendering; DejaVu remains fallback until licensed face ships.

## 4. Interaction rules
- **Launch**: single click on dock/launcher; binary resolved via `shutil.which`; missing binaries dropped from lists; no silent no-op. Field codes (`%U` etc.) stripped from `.desktop` Exec.
- **Focus**: bar shows focused window title via `_focused_window()`; wordmark always opens launcher; clock opens notifications.
- **App switching / focus model**: branded focus ring on the focused app label in the bar; window previews/raise via our switcher surface (replace stock Alt-Tab) driven by `_focused_window()` + wmctrl/xdotool; animations 120 ms ease-out transform/opacity; no stock Alt-Tab chrome visible.
- **Notifications**: apps call `org.freedesktop.Notifications`; centre toggles from clock; unread count badge (red pill, capped 99); OSD flashes on new notification.
- **Lock**: click/shortcut raises cover; all other surfaces hidden; Enter or unlock reveals; no password by design (stated on screen). No grab/modal loop (shared `Gtk.main()`).
- **First run**: welcome → software → installing → ready, state written to `setup/state.json`; status read by settings.
- **Snapshots/tiling**: `Super`+arrows tile, `Super+W/F/D`, workspace paging; hardware E2E pending.
- **Update**: timer checks daily; person applies; never unattended apply by default.

## 5. Replace-vs-theme decision per surface
| Surface | Replace or theme? | Rationale | Effort |
|---|---|---|---|
| Top bar / dock | **Replace** (done: amaara-shell) | Stock XFCE panel is the seam | shipped |
| App launcher | **Replace** (done) | reads real entries; branded | shipped |
| Lock screen | **Replace** (done) | cover over whole screen | shipped |
| Settings | **Replace** (done: amaara-settings) | XFCE settings describes XFCE | shipped |
| Notification server + centre + OSD | **Replace** (done) | system integration | shipped |
| Window chrome (titlebar) | **Theme (branded, required)** | xfwm frame part set; title-text bug must be resolved via trustworthy frame-window harness; no stock xfwm frame in primary flow | required |
| Wallpaper / GTK / icons | **Theme (branded, locked)** | branded tokens, font/icon lock | shipped |
| Browser (Chromium) | **Theme + remove stock chrome** | keep engine; suppress Chromium toolbars/titlebar and apply branded window chrome, fonts, icons; no stock Chromium menu bar in primary flow | required |
| Files (Thunar) | **Replace (custom, GTK-based)** | build Amaara Files (Python/GTK) reusing Thunar back-ends initially; no stock Thunar window chrome/menu bar in primary flow | required |
| Terminal (xfce4-terminal) | **Replace (custom, VTE)** | build Amaara Terminal on VTE with branded chrome; no stock terminal menu bar in primary flow | required |
| Recovery/rollback UI | **Replace** (done: amaara-recover owned terminal surface) | TT2 branded shell, never raw init | shipped |
| Boot splash (Plymouth) | **In scope** | branded boot/splash for display; reuse cream/ink/red tokens and licensed wordmark; keep Debian/systemd base | required |

## 6. Acceptance checklist
- [ ] Every surface in §2 has current evidence and a target-state note.
- [ ] Tokens in §3 match `os/BRAND.md` byte-for-byte where duplicated.
- [ ] Interaction rules in §4 are traceable to code paths in `amaara-shell` / `amaara-settings`.
- [ ] Replace-vs-theme decision stated for each app surface (§5).
- [ ] Unknowns listed (§7) and routed to architecture spike.
- [ ] Window chrome: branded titlebar/menu/focus states required for the normal flow; no stock xfwm frame.
- [ ] Browser, Files, Terminal: theme-or-replace decisions made with a concrete path to remove stock chrome/menu bars from the primary flow (no deferred.)
- [ ] Boot splash (Plymouth) and recovery/rollback screens designed (in scope).
- [ ] Typography: licensed brand-face plan and packaging cost included; DejaVu not the final wordmark.
- [ ] Motion and app switching: explicit transition/focus model; stock Alt-Tab replaced.
- [ ] Board review requested when ready.
- [ ] No code changes made by this task (verified: git diff limited to this doc).

## 7. Unknowns for the architecture spike
1. xfwm4 title-text bug — trustworthy measurement harness still needed (frame window capture after raising above kiosk browser; see BRAND.md).
2. Volume/brightness OSD: no hotkey daemon yet; volume watched by polling instead. Brightness OSD not implemented.
3. Window-tiling E2E test cannot run in the container (no keyboard); needs hardware QA.
4. Compositor-dependent fades (lock 200 ms, launcher opacity) unverified in container; verified on appliance target.
5. Branded recovery screen shipped as owned terminal surface (TTY2); graphical Plymouth splash still deferred.
6. Whether to theme Chromium internals (user-agent, homepage) beyond GTK flags.
7. Licensed brand serif availability & font packaging cost for replacing DejaVu.
8. Panel warning `xfce4-panel` from xfce4-session failsafe path is benign and non-configurable; session-ordering alternative unverified.

## 8. Evidence index (file paths)
- Brand tokens: `os/BRAND.md`
- Shell source: `os/overlay/usr/local/bin/amaara-shell`
- Settings source: `os/overlay/usr/local/bin/amaara-settings`
- Session: `os/scripts/openpc-session`
- Image config: `os/image/mkosi.conf`
- GTK defaults: `os/overlay/etc/xdg/gtk-3.0/settings.ini`
- xfconf locks: `os/overlay/etc/xdg/xfce4/xfconf/xfce-perchannel-xml/*.xml`
- xfwm theme: `os/overlay/usr/share/themes/Amaara/xfwm4/`
- Setup service: `services/setup` (state `setup/state.json`)
- Update: `os/scripts/ota-update`, `amaara-update`/`amaara-update.timer`
- Tests: `os/tests/test_branding.py`, `os/tests/test_theme.py`, `os/tests/test_shell.py`

## 9. Review
Board review requested. No remote mutations performed. Implementation tickets to be filed against THE-150 after review.
