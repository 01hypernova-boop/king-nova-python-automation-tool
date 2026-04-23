"""
Nova Watchdog — keeps nova.py running continuously.
Restarts Nova automatically if it crashes or exits unexpectedly.
Run once manually or via Windows Task Scheduler (see setup_autostart.ps1).
"""
import subprocess
import sys
import time
import os
from pathlib import Path
from datetime import datetime

NOVA_DIR = Path(__file__).parent
NOVA_SCRIPT = NOVA_DIR / "nova.py"
LOG_FILE = NOVA_DIR / "logs" / "watchdog.log"
PYTHON = sys.executable

RESTART_DELAY_SECONDS = 10   # wait before restarting after crash
MAX_FAST_CRASHES = 5         # if nova crashes this many times in FAST_CRASH_WINDOW seconds, pause longer
FAST_CRASH_WINDOW = 120      # seconds
LONG_PAUSE_SECONDS = 300     # wait 5 minutes if crashing repeatedly


def log(msg: str):
    ts = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
    entry = f"[{ts}] {msg}"
    print(entry, flush=True)
    try:
        LOG_FILE.parent.mkdir(exist_ok=True)
        with open(LOG_FILE, "a", encoding="utf-8") as f:
            f.write(entry + "\n")
    except Exception:
        pass


def main():
    log("Nova Watchdog started.")
    log(f"Watching: {NOVA_SCRIPT}")
    log(f"Python: {PYTHON}")

    crash_times: list[float] = []

    while True:
        log("Starting Nova...")
        start_time = time.time()

        try:
            proc = subprocess.run(
                [PYTHON, str(NOVA_SCRIPT)],
                cwd=str(NOVA_DIR),
            )
            exit_code = proc.returncode
        except KeyboardInterrupt:
            log("Watchdog stopped by user (Ctrl+C).")
            break
        except Exception as e:
            exit_code = -1
            log(f"Failed to start Nova: {e}")

        uptime = time.time() - start_time
        log(f"Nova exited with code {exit_code} after {uptime:.0f}s.")

        if exit_code == 0:
            log("Nova exited cleanly (code 0). Waiting before restart...")
            time.sleep(RESTART_DELAY_SECONDS)
            continue

        # Track crash times for fast-crash detection
        crash_times.append(time.time())
        crash_times = [t for t in crash_times if time.time() - t < FAST_CRASH_WINDOW]

        if len(crash_times) >= MAX_FAST_CRASHES:
            log(f"WARNING: {len(crash_times)} crashes in {FAST_CRASH_WINDOW}s — pausing {LONG_PAUSE_SECONDS}s before retry.")
            crash_times.clear()
            time.sleep(LONG_PAUSE_SECONDS)
        else:
            log(f"Restarting in {RESTART_DELAY_SECONDS}s... (crash #{len(crash_times)} in window)")
            time.sleep(RESTART_DELAY_SECONDS)


if __name__ == "__main__":
    main()
