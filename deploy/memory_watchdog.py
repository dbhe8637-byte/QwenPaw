#!/usr/bin/env python3
"""Low-overhead memory watcher for container cgroup v2/v1.

This is intentionally observational: clearing OS page cache or killing processes
would not make an oversized LLM fit inside the container memory limit.
"""
import json
import os
import sys
import time
from datetime import datetime, timezone

INTERVAL = max(15, int(os.getenv("MEMORY_WATCH_INTERVAL_SEC", "30")))
WARN_RATIO = float(os.getenv("MEMORY_WATCH_WARN_RATIO", "0.85"))
CRIT_RATIO = float(os.getenv("MEMORY_WATCH_CRIT_RATIO", "0.94"))


def number(path):
    try:
        with open(path, encoding="ascii") as stream:
            raw = stream.read().strip()
        return None if raw == "max" else int(raw)
    except (OSError, ValueError):
        return None


def read_usage():
    for used, limit in (
        ("/sys/fs/cgroup/memory.current", "/sys/fs/cgroup/memory.max"),
        ("/sys/fs/cgroup/memory/memory.usage_in_bytes", "/sys/fs/cgroup/memory/memory.limit_in_bytes"),
    ):
        u, l = number(used), number(limit)
        if u is not None and l and l < (1 << 60):
            return u, l
    return None, None


def main():
    last_level = None
    while True:
        used, limit = read_usage()
        ratio = used / limit if used is not None and limit else None
        level = "CRITICAL" if ratio is not None and ratio >= CRIT_RATIO else (
            "WARNING" if ratio is not None and ratio >= WARN_RATIO else "OK"
        )
        # Emit state changes and periodic heartbeat, without flooding logs.
        if level != last_level:
            print(json.dumps({
                "component": "memory-watchdog",
                "timestamp": datetime.now(timezone.utc).isoformat(),
                "level": level,
                "used_bytes": used,
                "limit_bytes": limit,
                "usage_percent": round(ratio * 100, 1) if ratio is not None else None,
                "note": "No forced cache clearing or process termination",
            }), flush=True)
            last_level = level
        time.sleep(INTERVAL)


if __name__ == "__main__":
    try:
        main()
    except KeyboardInterrupt:
        sys.exit(0)
