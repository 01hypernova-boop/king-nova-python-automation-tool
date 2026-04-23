"""
shadow_controller.py � Windows-side client for Nova's Shadow Desktop.

Thin wrapper over the HTTP control plane in docker/shadow_agent.py.
nova.py imports this module and exposes its methods as SHADOW_* tools
to the LangGraph loop.

Design rules:
- Pure pixels. No DOM. No CSS selectors. Coordinates only.
- All calls return dict with .ok and either result fields or .error.
- Screenshots are returned as base64 PNG so they can be piped straight
  into a VLM call without filesystem juggling.
- Fail loud: if the container is down, every method returns
  {ok: False, error: 'shadow desktop unreachable'} � nova.py should
  treat that as a hard abort, not silently fall back to naked Playwright.
"""
from __future__ import annotations

import base64
import os
from pathlib import Path
from typing import Any

import requests

SHADOW_BASE = os.environ.get("NOVA_SHADOW_URL", "http://127.0.0.1:7900")
DEFAULT_TIMEOUT = 15.0


class ShadowError(RuntimeError):
    pass


def _post(path: str, payload: dict[str, Any], timeout: float = DEFAULT_TIMEOUT) -> dict:
    try:
        r = requests.post(f"{SHADOW_BASE}{path}", json=payload, timeout=timeout)
        r.raise_for_status()
        return r.json()
    except requests.RequestException as e:
        return {"ok": False, "error": f"shadow desktop unreachable: {e}"}


def _get(path: str, params: dict | None = None, timeout: float = DEFAULT_TIMEOUT) -> dict:
    try:
        r = requests.get(f"{SHADOW_BASE}{path}", params=params or {}, timeout=timeout)
        r.raise_for_status()
        return r.json()
    except requests.RequestException as e:
        return {"ok": False, "error": f"shadow desktop unreachable: {e}"}


# ---------- public API ----------

def is_alive() -> bool:
    """Cheap probe � nova.py should call this before any SHADOW_* op."""
    try:
        return bool(_get("/health", timeout=2.0).get("ok"))
    except Exception:
        return False


def see(save_as: str | None = None, max_w: int = 1440) -> dict:
    """Capture screenshot. Returns {ok, w, h, png_b64} (or path if save_as)."""
    params: dict[str, str] = {"max_w": str(max_w)}
    if save_as:
        params["save"] = save_as
    return _get("/screenshot", params=params, timeout=20.0)


def see_to_file(path: str | Path, max_w: int = 1440) -> dict:
    """Capture screenshot and write to a host-side file. Returns {ok, path}."""
    res = see(max_w=max_w)
    if not res.get("ok"):
        return res
    p = Path(path)
    p.parent.mkdir(parents=True, exist_ok=True)
    p.write_bytes(base64.b64decode(res["png_b64"]))
    return {"ok": True, "path": str(p), "w": res["w"], "h": res["h"]}


def click(x: int, y: int, button: str = "left", double: bool = False) -> dict:
    btn_map = {"left": "1", "middle": "2", "right": "3"}
    return _post("/click", {"x": x, "y": y, "button": btn_map.get(button, "1"), "double": double})


def move(x: int, y: int) -> dict:
    return _post("/move", {"x": x, "y": y})


def type_text(text: str, delay_ms: int = 30) -> dict:
    return _post("/type", {"text": text, "delay_ms": delay_ms}, timeout=120.0)


def key(chord: str) -> dict:
    """e.g. 'Return', 'Escape', 'ctrl+l', 'alt+Tab', 'ctrl+shift+t'."""
    return _post("/key", {"chord": chord})


def scroll(direction: str = "down", clicks: int = 3) -> dict:
    return _post("/scroll", {"direction": direction, "clicks": clicks})


def open_browser(url: str = "about:blank") -> dict:
    return _post("/open_browser", {"url": url}, timeout=30.0)


def shell(cmd: str, detach: bool = False, timeout: int = 30) -> dict:
    """Escape hatch � run a shell command inside the container."""
    return _post("/exec", {"cmd": cmd, "detach": detach, "timeout": timeout},
                 timeout=float(timeout + 5))


# ---------- selftest ----------

def _selftest() -> int:
    print(f"[selftest] target = {SHADOW_BASE}")
    if not is_alive():
        print("  FAIL: /health unreachable. Is the container up?")
        return 1
    print("  ok: /health")
    r = see()
    if not r.get("ok"):
        print(f"  FAIL: screenshot: {r}")
        return 1
    print(f"  ok: screenshot {r['w']}x{r['h']} ({len(r['png_b64'])} b64 chars)")
    r = move(100, 100)
    print(f"  {'ok' if r.get('ok') else 'FAIL'}: move(100,100)")
    r = key("Escape")
    print(f"  {'ok' if r.get('ok') else 'FAIL'}: key(Escape)")
    print("[selftest] done")
    return 0


if __name__ == "__main__":
    import sys
    if "--selftest" in sys.argv:
        sys.exit(_selftest())
    print("Usage: python tools/shadow_controller.py --selftest")
