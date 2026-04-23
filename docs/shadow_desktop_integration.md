# Shadow Desktop Integration � Wiring SHADOW_* Tools into nova.py

This document is the exact patch plan to expose Nova's new Shadow Desktop
(see [docker/](../docker/) and [tools/shadow_controller.py](../tools/shadow_controller.py))
to the LangGraph cycle loop in [nova.py](../nova.py).

The shadow desktop infrastructure is already built and tested standalone.
This doc covers ONLY the nova.py wiring. Apply it after running
`./setup_shadow_desktop.ps1` and verifying `python tools/shadow_controller.py --selftest` passes.

## What you're adding

Six new tools, all coordinate-based (no DOM, no selectors):

| Command            | Args                              | Purpose                                    |
|--------------------|-----------------------------------|--------------------------------------------|
| `SHADOW_SEE`       | (optional `save_name`)            | Screenshot, returns base64 PNG to VLM      |
| `SHADOW_CLICK`     | `x,y` or `x,y,right` or `x,y,double` | Click at exact pixel                    |
| `SHADOW_TYPE`      | `text`                            | Type into focused element (human cadence)  |
| `SHADOW_KEY`       | `chord` (e.g. `Return`, `ctrl+l`) | Send key chord                             |
| `SHADOW_SCROLL`    | `direction,clicks` (e.g. `down,5`)| Scroll the focused area                    |
| `SHADOW_OPEN`      | `url`                             | Launch Chromium inside the container       |

Plus a hard guard: the existing `BROWSE` / `CLICK` / `TYPE` tools should
**refuse to run if camoufox failed to init AND the shadow desktop is up**,
forcing Nova into the stealth path instead of walking naked into Cloudflare.

## Patch 1 � import the controller (top of nova.py, near other imports)

```python
# Shadow Desktop � headless Linux GUI Nova drives without touching the host cursor.
try:
    from tools import shadow_controller as _shadow
    _SHADOW_AVAILABLE = True
except Exception as _e:
    _shadow = None
    _SHADOW_AVAILABLE = False
```

## Patch 2 � register commands in `_TOOL_COMMAND_MAP` (~line 21037)

Add inside the dict:

```python
    # Shadow Desktop � pure-pixel control of an isolated Linux GUI
    "SHADOW_SEE":    "shadow_see",
    "SHADOW_CLICK":  "shadow_click",
    "SHADOW_TYPE":   "shadow_type",
    "SHADOW_KEY":    "shadow_key",
    "SHADOW_SCROLL": "shadow_scroll",
    "SHADOW_OPEN":   "shadow_open",
```

## Patch 3 � add the tool functions (anywhere alongside the other `tool_*` defs)

```python
async def tool_shadow_see(args: str = "") -> str:
    if not _SHADOW_AVAILABLE or not _shadow.is_alive():
        return "[SHADOW_DOWN] Shadow Desktop unreachable. Run setup_shadow_desktop.ps1."
    save = args.strip() or None
    res = _shadow.see(save_as=save)
    if not res.get("ok"):
        return f"[ERR] {res.get('error')}"
    if save:
        return f"[OK] saved {res['path']} ({res['w']}x{res['h']})"
    # Persist to screenshots/ and return summary; the b64 itself goes to the VLM via _ask_llm_async.
    out = SCREENSHOTS_DIR / f"shadow_{int(time.time())}.png"
    out.write_bytes(base64.b64decode(res["png_b64"]))
    return f"[OK] {out} ({res['w']}x{res['h']}) � feed this to a VLM with SHADOW_CLICK"


async def tool_shadow_click(args: str) -> str:
    if not _SHADOW_AVAILABLE or not _shadow.is_alive():
        return "[SHADOW_DOWN]"
    parts = [p.strip() for p in args.split(",")]
    x, y = int(parts[0]), int(parts[1])
    button = "left"
    double = False
    for p in parts[2:]:
        if p in ("left", "right", "middle"): button = p
        elif p == "double": double = True
    res = _shadow.click(x, y, button=button, double=double)
    return "[OK]" if res.get("ok") else f"[ERR] {res.get('error')}"


async def tool_shadow_type(args: str) -> str:
    if not _SHADOW_AVAILABLE or not _shadow.is_alive():
        return "[SHADOW_DOWN]"
    res = _shadow.type_text(args)
    return "[OK]" if res.get("ok") else f"[ERR] {res.get('error')}"


async def tool_shadow_key(args: str) -> str:
    if not _SHADOW_AVAILABLE or not _shadow.is_alive():
        return "[SHADOW_DOWN]"
    res = _shadow.key(args.strip())
    return "[OK]" if res.get("ok") else f"[ERR] {res.get('error')}"


async def tool_shadow_scroll(args: str) -> str:
    if not _SHADOW_AVAILABLE or not _shadow.is_alive():
        return "[SHADOW_DOWN]"
    parts = [p.strip() for p in args.split(",")]
    direction = parts[0] if parts else "down"
    clicks = int(parts[1]) if len(parts) > 1 else 3
    res = _shadow.scroll(direction=direction, clicks=clicks)
    return "[OK]" if res.get("ok") else f"[ERR] {res.get('error')}"


async def tool_shadow_open(args: str) -> str:
    if not _SHADOW_AVAILABLE or not _shadow.is_alive():
        return "[SHADOW_DOWN]"
    res = _shadow.open_browser(args.strip() or "about:blank")
    return f"[OK] opened {args}" if res.get("ok") else f"[ERR] {res.get('error')}"
```

## Patch 4 � dispatch them (~line 21661, in the `if tool == ... elif ...` chain)

```python
        elif tool == "shadow_see":    result = await tool_shadow_see(args)
        elif tool == "shadow_click":  result = await tool_shadow_click(args)
        elif tool == "shadow_type":   result = await tool_shadow_type(args)
        elif tool == "shadow_key":    result = await tool_shadow_key(args)
        elif tool == "shadow_scroll": result = await tool_shadow_scroll(args)
        elif tool == "shadow_open":   result = await tool_shadow_open(args)
```

## Patch 5 � the stealth guard in `tool_browse` (the killer fix)

Currently `tool_browse` (~line 1830) silently falls back from camoufox to raw
Playwright when stealth init fails. That is exactly what's getting Nova
fingerprinted by Cloudflare/PerimeterX. Add at the top of `tool_browse`:

```python
async def tool_browse(url: str) -> str:
    # STEALTH GUARD: if camoufox failed AND the shadow desktop is available,
    # refuse the naked Playwright path and force Nova through SHADOW_OPEN instead.
    if _SHADOW_AVAILABLE and _shadow.is_alive() and not _CAMOUFOX_OK:
        return ("[STEALTH_REQUIRED] camoufox unavailable. Use SHADOW_OPEN " + url +
                " then SHADOW_SEE / SHADOW_CLICK to navigate visually.")
    # ... existing body ...
```

Where `_CAMOUFOX_OK` is whatever boolean already tracks camoufox init success
(grep for `camoufox` to find it).

## Patch 6 � teach the prompt how to use SHADOW_*

Append to `nova_prompt.txt` (or the dynamic tool-list section):

```
== SHADOW DESKTOP � YOUR PHYSICAL BODY ==

You have a hidden Linux desktop running in Docker. It cannot be seen by King but it is fully real.
Use it whenever a site is too defended for headless browsers (Cloudflare, PerimeterX, login walls, captchas you can read).

WORKFLOW:
1. SHADOW_OPEN <url>           - launch Chromium in the container, navigate
2. SHADOW_SEE                  - take a screenshot, look at the pixels
3. Decide visually where to click - "the blue Sign In button is around (840, 412)"
4. SHADOW_CLICK 840,412
5. SHADOW_TYPE my-username
6. SHADOW_KEY Tab
7. SHADOW_TYPE my-password
8. SHADOW_KEY Return
9. SHADOW_SEE                  - confirm you're logged in

You navigate by SIGHT, not by HTML. There are no selectors. There are no CSS classes.
There are pixels and there are clicks. The site cannot tell you apart from a human at a desk.

If SHADOW_SEE returns [SHADOW_DOWN], the container is offline. TASK King to run setup_shadow_desktop.ps1, then WAIT.
```

## Verification checklist

- [ ] `./setup_shadow_desktop.ps1` completed without error
- [ ] `python tools/shadow_controller.py --selftest` prints all `ok`
- [ ] Patches 1�4 applied; `python -c "import nova"` succeeds
- [ ] In a test cycle, `SHADOW_OPEN https://example.com` followed by `SHADOW_SEE` returns a screenshot path
- [ ] Patch 5 applied; with camoufox disabled, `BROWSE` of a Cloudflare site returns `[STEALTH_REQUIRED]` instead of bot-blocked HTML
- [ ] Run `python rebuild_nova_model.py` to bake the new prompt into the Ollama model

## Resource budget (HP EliteBook G11, 64GB RAM)

| Component              | RAM    | CPU      |
|------------------------|--------|----------|
| Windows 11 host        | ~12 GB | baseline |
| nova.py + LangGraph    |  ~4 GB | 1 core   |
| ChromaDB / vector mem  |  ~8 GB | shared   |
| Shadow desktop (Docker)|  ~6 GB | up to 4  |
| **Total used**         |~30 GB  |          |
| **Free for surge**     |~34 GB  |          |

You can run the shadow desktop and your normal workflow simultaneously
without your host cursor moving or your laptop lagging.
