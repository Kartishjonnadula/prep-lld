#!/usr/bin/env python3
"""Run every extracted lesson module in this folder and report pass/fail.

Usage:
    python3 run_all.py          # run everything
    python3 run_all.py day50    # run modules whose name contains 'day50'

Each module embeds its own tests via a no-dependency shim, so NO pytest or
other packages are required. Exit code is nonzero if any module fails.
"""
import glob
import os
import subprocess
import sys

here = os.path.dirname(os.path.abspath(__file__))
filt = sys.argv[1] if len(sys.argv) > 1 else ""

mods = sorted(glob.glob(os.path.join(here, "day*.py")))
mods = [m for m in mods if filt in os.path.basename(m)]

passed, failed = 0, 0
failures = []
for m in mods:
    name = os.path.basename(m)
    try:
        r = subprocess.run([sys.executable, m], capture_output=True, text=True, timeout=60)
        if r.returncode == 0:
            passed += 1
            print(f"[PASS] {name}")
        else:
            failed += 1
            last = (r.stderr.strip().splitlines() or ["nonzero exit"])[-1]
            failures.append((name, last))
            print(f"[FAIL] {name} :: {last}")
    except subprocess.TimeoutExpired:
        failed += 1
        failures.append((name, "timeout"))
        print(f"[FAIL] {name} :: timeout")

print(f"\n{passed} passed, {failed} failed, {len(mods)} total")
sys.exit(1 if failed else 0)
