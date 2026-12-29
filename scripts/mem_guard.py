#!/usr/bin/env python3
"""mem_guard.py — 2G ECS guard for memory-heavy DSH plugin scripts.

Applies three cheap safeguards without changing any business output:
  1. RLIMIT_AS (default 1000 MB) on the calling process, so a runaway script
     fails cleanly with MemoryError instead of thrashing the whole host.
  2. Fail-fast if MemAvailable < 250 MB (another task already holds the RAM).
  3. Non-blocking flock so at most one heavy script runs at a time; prevents
     two ~500 MB scripts from stacking past the 80% memory alert threshold.

Usage at the top of main():
    from mem_guard import acquire
    _mem_guard = acquire("fetch_plugins")
Keep `_mem_guard` alive until main() returns; flock releases on process exit.
"""
import fcntl
import os
import resource
import sys

LOCK_PATH = "/tmp/dsh-mem-heavy.lock"
DEFAULT_AS_MB = 1000
MIN_AVAILABLE_MB = 250


def available_mb():
    try:
        with open("/proc/meminfo", encoding="utf-8") as fh:
            for line in fh:
                if line.startswith("MemAvailable:"):
                    return int(line.split()[1]) // 1024
    except Exception:
        pass
    return 9999


def acquire(name="heavy-script", cap_mb=DEFAULT_AS_MB, min_available_mb=MIN_AVAILABLE_MB):
    try:
        cap = cap_mb * 1024 * 1024
        resource.setrlimit(resource.RLIMIT_AS, (cap, cap))
    except Exception:
        pass

    avail = available_mb()
    if avail < min_available_mb:
        print(f"[mem_guard] {name}: MemAvailable={avail}MB < {min_available_mb}MB; "
              f"refuse to start to protect the host", flush=True)
        sys.exit(2)

    fp = open(LOCK_PATH, "a+", encoding="utf-8")
    try:
        fcntl.flock(fp.fileno(), fcntl.LOCK_EX | fcntl.LOCK_NB)
    except BlockingIOError:
        try:
            with open(LOCK_PATH, encoding="utf-8") as holder:
                owner = holder.read().strip()
        except Exception:
            owner = "unknown"
        print(f"[mem_guard] {name}: another heavy script is running ({owner}); "
              f"refuse to run concurrently", flush=True)
        fp.close()
        sys.exit(3)

    fp.seek(0)
    fp.truncate()
    fp.write(f"{name} pid={os.getpid()}\n")
    fp.flush()
    print(f"[mem_guard] {name}: MemAvailable={avail}MB, RLIMIT_AS={cap_mb}MB", flush=True)
    return fp
