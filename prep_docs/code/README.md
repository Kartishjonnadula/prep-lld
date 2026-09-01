# Runnable Code

Auto-extracted, executable Python for the lessons. **No dependencies required** —
each module embeds its own tests via a tiny no-dependency shim, so plain `python3` runs them.

## Run

```bash
# run one day's code + its embedded tests
python3 code/day50_rate_limiter.py

# run EVERYTHING and get a pass/fail report
python3 code/run_all.py

# run a subset
python3 code/run_all.py day5     # all day5x modules
```

A module that prints `N passed, 0 failed` (or `module imported OK`) is working.

## What's here

- **52 of 56 days** have a runnable `dayNN_*.py` module.
- The **4 without code** are design-only or build-on-previous days:
  - `day12_parking_lot_design` — design phase (code lives in day13).
  - `day23_lru_cache_threadsafe` — builds on day22's module; read it in the lesson
    alongside `day22_lru_cache_design.py`.
  - `day30_text_editor_design` — design phase (code lives in day31).
  - `day32_chess_design` — design phase (code lives in day33).

## Important

- **The lesson markdown is the source of truth.** These files are extracted for
  hands-on running and experimentation. If a lesson and its extract ever differ,
  trust the lesson.
- The embedded test shim is intentionally minimal (it runs zero-argument `test_*`
  functions). If you want richer testing, install pytest (`pip install pytest`) and
  run `pytest` against the original code blocks.
- Concurrency modules start real threads; they finish quickly but may print
  interleaved output — that's expected.

## Verified

All 52 modules were executed and exit cleanly (`0 passed-or-imported, 0 failed`) at
extraction time via `run_all.py`.
