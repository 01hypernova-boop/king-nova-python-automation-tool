#!/usr/bin/env bash
# Boot order: Xvfb -> XFCE session -> shadow_agent HTTP server.
set -euo pipefail

: "${SCREEN_W:=1440}"
: "${SCREEN_H:=900}"
: "${SCREEN_D:=24}"
: "${DISPLAY:=:99}"

# Clean stale Xvfb lock files from previous (crash/stop) runs — without this,
# restart causes "Server is already active for display 99" and Xvfb never starts.
DISP_NUM="${DISPLAY#:}"
rm -f "/tmp/.X${DISP_NUM}-lock" "/tmp/.X11-unix/X${DISP_NUM}" 2>/dev/null || true

# Start virtual framebuffer
Xvfb "$DISPLAY" -screen 0 "${SCREEN_W}x${SCREEN_H}x${SCREEN_D}" -ac +extension RANDR &
XVFB_PID=$!

# Wait for display
for i in {1..30}; do
    if xdpyinfo -display "$DISPLAY" >/dev/null 2>&1; then break; fi
    sleep 0.2
done

# Start XFCE session in background (gives us a real desktop env, not a black screen)
dbus-launch --exit-with-session startxfce4 >/tmp/xfce.log 2>&1 &

# Start the HTTP control plane
exec python3 /home/nova/shadow_agent.py
