#!/bin/bash
set -e

rm -f /tmp/.X1-lock /tmp/.X11-unix/X1

echo "==> Starting Xvfb (virtual display :1)..."
Xvfb :1 -screen 0 "${SCREEN_WIDTH}x${SCREEN_HEIGHT}x${SCREEN_DEPTH}" &
XVFB_PID=$!

# Чекаємо поки Xvfb створить lock-файл (надійніше ніж xdpyinfo)
for i in $(seq 1 20); do
    [ -e /tmp/.X1-lock ] && echo "    Xvfb is ready." && break
    sleep 0.3
done

echo "==> Starting Chrome (remote debugging on internal :9221)..."
# Chrome завжди бінdiться на 127.0.0.1 — socat пробросить на 0.0.0.0:9222
google-chrome \
    --no-sandbox \
    --disable-dev-shm-usage \
    --use-gl=swiftshader \
    --use-angle=swiftshader \
    --remote-debugging-port=9221 \
    --window-size="${SCREEN_WIDTH},${SCREEN_HEIGHT}" \
    --start-maximized \
    --user-data-dir=/tmp/chrome-profile \
    --disable-blink-features=AutomationControlled \
    --disable-features=IsolateOrigins,site-per-process,MediaSessionService \
    --flag-switches-begin --disable-site-isolation-trials --flag-switches-end \
    --log-level=3 \
    "$@" 2>/dev/null &
CHROME_PID=$!

echo "==> Waiting for Chrome DevTools to be ready..."
for i in $(seq 1 30); do
    curl -sf http://127.0.0.1:9221/json/version >/dev/null 2>&1 && break
    sleep 0.5
done

echo "==> Starting socat bridge (0.0.0.0:9222 -> 127.0.0.1:9221)..."
socat TCP-LISTEN:9222,fork,reuseaddr TCP:127.0.0.1:9221 &
SOCAT_PID=$!

echo "==> Starting x11vnc..."
if [ -n "$VNC_PASSWORD" ]; then
    x11vnc -display :1 -passwd "$VNC_PASSWORD" \
        -listen 0.0.0.0 -xkb -forever -shared -noxdamage &
else
    x11vnc -display :1 -nopw \
        -listen 0.0.0.0 -xkb -forever -shared -noxdamage &
fi
VNC_PID=$!

echo "==> Starting noVNC (web UI on :6080)..."
websockify --web=/usr/share/novnc/ 6080 localhost:5900 &
NOVNC_PID=$!

echo ""
echo "============================================"
echo " Chrome Docker is running!"
echo "============================================"
echo " Visual access (browser):  http://localhost:6080/vnc.html"
echo " VNC client:               localhost:5900"
echo " Chrome DevTools (Python): localhost:9222"
[ -n "$VNC_PASSWORD" ] && echo " VNC password:             $VNC_PASSWORD"
echo "============================================"
echo ""

# Keep container alive; kill all children on exit
trap "kill $XVFB_PID $CHROME_PID $VNC_PID $NOVNC_PID $SOCAT_PID 2>/dev/null; exit 0" SIGTERM SIGINT
wait $CHROME_PID
