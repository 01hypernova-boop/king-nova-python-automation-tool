"""
Nova Shadow Desktop control plane.

Runs INSIDE the Docker container. Exposes a minimal HTTP API on :7900
that the Windows-side controller (tools/shadow_controller.py) calls.

All actions execute against the Xvfb display via xdotool / scrot.
No DOM. No selectors. Pure pixels and OS-level input.
"""
from __future__ import annotations

import base64
import io
import os
import shlex
import subprocess
import time
from pathlib import Path

from flask import Flask, jsonify, request
from PIL import Image

DISPLAY = os.environ.get("DISPLAY", ":99")
SHARED = Path("/shared")
SHARED.mkdir(parents=True, exist_ok=True)

app = Flask(__name__)


def _run(cmd: list[str], timeout: int = 10) -> tuple[int, str, str]:
    env = os.environ.copy()
    env["DISPLAY"] = DISPLAY
    p = subprocess.run(cmd, capture_output=True, text=True, env=env, timeout=timeout)
    return p.returncode, p.stdout, p.stderr


@app.get("/health")
def health():
    rc, out, _ = _run(["xdpyinfo", "-display", DISPLAY])
    return jsonify(ok=(rc == 0), display=DISPLAY)


@app.get("/screenshot")
def screenshot():
    """Capture the virtual display. Returns base64 PNG by default,
    or saves to /shared/<name>.png if ?save=name is given."""
    save = request.args.get("save")
    out_path = SHARED / f"{save}.png" if save else SHARED / "_tmp.png"
    try:
        rc, _, err = _run(["scrot", "-z", str(out_path)])
    except subprocess.TimeoutExpired:
        return jsonify(ok=False, error="scrot timed out — display may be frozen"), 400
    except Exception as e:
        return jsonify(ok=False, error=f"scrot error: {e}"), 400
    if rc != 0:
        return jsonify(ok=False, error=err.strip() or "scrot failed"), 400
    img = Image.open(out_path)
    # Optional downscale for VLM token cost
    max_w = int(request.args.get("max_w", "1440"))
    if img.width > max_w:
        ratio = max_w / img.width
        img = img.resize((max_w, int(img.height * ratio)), Image.LANCZOS)
        img.save(out_path)
    if save:
        return jsonify(ok=True, path=str(out_path), w=img.width, h=img.height)
    buf = io.BytesIO()
    img.save(buf, format="PNG")
    return jsonify(
        ok=True,
        w=img.width,
        h=img.height,
        png_b64=base64.b64encode(buf.getvalue()).decode("ascii"),
    )


@app.post("/click")
def click():
    try:
        j = request.get_json(force=True) or {}
        x = int(j["x"])
        y = int(j["y"])
        # Sanity-check coordinates — reject obviously out-of-bounds values
        screen_w = int(os.environ.get("SCREEN_W", "1440"))
        screen_h = int(os.environ.get("SCREEN_H", "900"))
        if not (0 <= x <= screen_w and 0 <= y <= screen_h):
            return jsonify(ok=False, error=f"coordinate ({x},{y}) out of screen bounds ({screen_w}x{screen_h}). Try SHADOW_SEE again to get fresh element positions."), 400
        button = str(j.get("button", "1"))  # 1=left 2=middle 3=right
        double = bool(j.get("double", False))
        _run(["xdotool", "mousemove", "--sync", str(x), str(y)])
        args = ["xdotool", "click", "--repeat", "2" if double else "1", button]
        rc, _, err = _run(args)
        return jsonify(ok=(rc == 0), error=err.strip() or None)
    except (KeyError, ValueError) as e:
        return jsonify(ok=False, error=f"invalid click payload — missing or bad x/y: {e}"), 400
    except subprocess.TimeoutExpired:
        return jsonify(ok=False, error="xdotool click timed out — display may be unresponsive"), 400
    except Exception as e:
        return jsonify(ok=False, error=f"click failed: {e}"), 400


@app.post("/move")
def move():
    try:
        j = request.get_json(force=True) or {}
        x, y = int(j["x"]), int(j["y"])
        screen_w = int(os.environ.get("SCREEN_W", "1440"))
        screen_h = int(os.environ.get("SCREEN_H", "900"))
        if not (0 <= x <= screen_w and 0 <= y <= screen_h):
            return jsonify(ok=False, error=f"coordinate ({x},{y}) out of screen bounds ({screen_w}x{screen_h})"), 400
        rc, _, err = _run(["xdotool", "mousemove", "--sync", str(x), str(y)])
        return jsonify(ok=(rc == 0), error=err.strip() or None)
    except (KeyError, ValueError) as e:
        return jsonify(ok=False, error=f"invalid move payload: {e}"), 400
    except subprocess.TimeoutExpired:
        return jsonify(ok=False, error="xdotool move timed out"), 400
    except Exception as e:
        return jsonify(ok=False, error=f"move failed: {e}"), 400


@app.post("/type")
def type_text():
    try:
        j = request.get_json(force=True) or {}
        text = j["text"]
        delay = int(j.get("delay_ms", 30))  # human-ish typing cadence
        rc, _, err = _run(["xdotool", "type", "--delay", str(delay), "--", text], timeout=120)
        return jsonify(ok=(rc == 0), error=err.strip() or None)
    except Exception as e:
        return jsonify(ok=False, error=f"type failed: {e}"), 200


@app.post("/key")
def key():
    """Send a key chord, e.g. 'Return', 'ctrl+l', 'alt+Tab'."""
    try:
        j = request.get_json(force=True) or {}
        chord = j["chord"]
        rc, _, err = _run(["xdotool", "key", "--", chord])
        return jsonify(ok=(rc == 0), error=err.strip() or None)
    except Exception as e:
        return jsonify(ok=False, error=f"key failed: {e}"), 200


@app.post("/scroll")
def scroll():
    try:
        j = request.get_json(force=True) or {}
        direction = j.get("direction", "down")  # up|down|left|right
        clicks = int(j.get("clicks", 3))
        btn = {"up": "4", "down": "5", "left": "6", "right": "7"}[direction]
        args = ["xdotool", "click", "--repeat", str(clicks), btn]
        rc, _, err = _run(args)
        return jsonify(ok=(rc == 0), error=err.strip() or None)
    except Exception as e:
        return jsonify(ok=False, error=f"scroll failed: {e}"), 200


@app.post("/exec")
def exec_cmd():
    """Run an arbitrary shell command inside the container.
    Use sparingly � this is the escape hatch for opening a browser,
    launching a script, etc. NOT for general code execution.
    """
    j = request.get_json(force=True) or {}
    cmd = j["cmd"]
    detach = bool(j.get("detach", False))
    if detach:
        subprocess.Popen(cmd, shell=True, env={**os.environ, "DISPLAY": DISPLAY})
        return jsonify(ok=True, detached=True)
    rc, out, err = _run(["bash", "-lc", cmd], timeout=int(j.get("timeout", 30)))
    return jsonify(ok=(rc == 0), stdout=out, stderr=err, code=rc)


@app.post("/open_browser")
def open_browser():
    j = request.get_json(force=True) or {}
    url = j.get("url", "about:blank")

    # --- Check if Chromium is already open ---
    check = subprocess.run(["pgrep", "-f", "chromium-browser"], capture_output=True, text=True)
    chromium_running = bool(check.returncode == 0 and check.stdout.strip())

    if chromium_running:
        # Navigate the existing window rather than spawning a second instance.
        # Ctrl+L = focus address bar, type URL, press Enter.
        env = {**os.environ, "DISPLAY": DISPLAY}
        subprocess.run(["xdotool", "search", "--class", "Chromium", "windowraise"], env=env, capture_output=True)
        subprocess.run(["xdotool", "search", "--class", "Chromium", "windowfocus", "--sync"], env=env, capture_output=True)
        time.sleep(0.3)
        subprocess.run(["xdotool", "key", "ctrl+l"], env=env, capture_output=True)
        time.sleep(0.2)
        subprocess.run(["xdotool", "type", "--clearmodifiers", "--", url], env=env, capture_output=True)
        subprocess.run(["xdotool", "key", "Return"], env=env, capture_output=True)
        time.sleep(4.0)  # let the page load
        return jsonify(ok=True, url=url, reused=True)

    # --- Launch fresh Chromium ---
    # --no-first-run/--no-default-browser-check keep startup clean.
    # --user-data-dir keeps cookies between launches.
    # --start-maximized ensures the window fills the virtual display so scrot captures it.
    cmd = (
        "chromium-browser --no-first-run --no-default-browser-check "
        "--start-maximized "
        f"--user-data-dir=/home/nova/.config/chromium-nova "
        f"--window-size={os.environ.get('SCREEN_W','1440')},{os.environ.get('SCREEN_H','900')} "
        f"{shlex.quote(url)}"
    )
    subprocess.Popen(cmd, shell=True, env={**os.environ, "DISPLAY": DISPLAY})
    time.sleep(4.0)  # wait for Chromium to render before scrot captures

    # Raise window to the front — without this, scrot captures the XFCE desktop underneath.
    env = {**os.environ, "DISPLAY": DISPLAY}
    for _ in range(3):  # retry a few times in case window manager is slow
        rc, _, _ = _run(["xdotool", "search", "--onlyvisible", "--class", "Chromium",
                         "windowraise"])
        if rc == 0:
            _run(["xdotool", "search", "--onlyvisible", "--class", "Chromium", "windowfocus", "--sync"])
            break
        time.sleep(1.0)

    return jsonify(ok=True, url=url)


if __name__ == "__main__":
    app.run(host="0.0.0.0", port=7900, threaded=True)
