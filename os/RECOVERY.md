# AmaaraOS recovery

This is the owned recovery path for the A/B slot + branded desktop experience.
No raw systemd/init output is shown on the normal or recovery path.

## Reachability (how to reach recovery)
- Normal: boot → `openpc.target` → openpc-session → desktop (setup until complete).
- Recovery shell: TT2 (Ctrl+Alt+F2) runs `amaara-recovery.service`, which owns the
  terminal and shows the branded recovery surface (`amaara-recover`).
- Automatic: systemd-boot decrement counter; after three failed boots the previous
  slot boots and `openpc-bless` runs on the good slot.

## Designed states
1. Boot splash / handoff — firmware to systemd to openpc-session (kiosk setup or desktop).
2. First-run setup — licence, model, network, handover; keyboardless (BLE provisioning).
3. Update — available / downloading / verifying / applying / reboot (signed manifest).
4. Failed update + 3-try rollback — previous slot, then recovery shell.
5. Recovery — this shell / reinstall / factory reset.

## Consistent errors
- no network → amber LED, provision service retries (5 in 300 s)
- missing model → settings "needs attention" badge; engine stays healthy
- full disk → read-only root refuses writes; cause reported
- service failure → unit exits, `/run/openpc/attention` written, LED amber
- attention flag is the single "something is wrong" signal

## Owned surfaces
- `os/scripts/amaara-recover` (also `os/overlay/usr/local/bin/amaara-recover`)
- `os/overlay/etc/systemd/system/amaara-recovery.service`
Recovery is always reachable from TT2 (Ctrl+Alt+F2).

