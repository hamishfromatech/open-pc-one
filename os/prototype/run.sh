#!/bin/bash
# Runnable prototype of the recommended Option A session.
#
# Proves the critical path on a VM/container with a display: start Xvfb, start
# xfwm4, start the branded shell, then open the four apps the dock ships with.
# It does not build or install anything; point OPENPC_ROOT at a checkout that
# contains os/overlay for the branded theme.
set -euo pipefail

DISPLAY_NUM="${DISPLAY_NUM:-:99}"
SS="${SCREEN:-1280x800x24}"
export DISPLAY="$DISPLAY_NUM"

Xvfb "$DISPLAY_NUM" -screen 0 "$SS" -nolisten tcp -noreset &
for _ in $(seq 1 100); do xdpyinfo >/dev/null 2>&1 && break; sleep 0.1; done

xfsettingsd &
xfwm4 --replace &
xfdesktop &

if [ -x "${OPENPC_ROOT:-.}/os/overlay/usr/local/bin/amaara-shell" ]; then
  "${OPENPC_ROOT:-.}/os/overlay/usr/local/bin/amaara-shell" &
fi

# Critical path: open the four dock apps.
chromium --no-first-run --window-size=800,600 >/dev/null 2>&1 &
thunar >/dev/null 2>&1 &
xfce4-terminal >/dev/null 2>&1 &
python3 "${OPENPC_ROOT:-.}/os/overlay/usr/local/bin/amaara-settings" >/dev/null 2>&1 &

echo "session prototype up on $DISPLAY_NUM (pid group above)"
