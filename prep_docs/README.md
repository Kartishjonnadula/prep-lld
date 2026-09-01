# FAANG Senior SWE — Progressive LLD/OOD Program

An interactive, design-first mentorship program. Python-primary. Built from `../prep.md`.

> **New here? Open [`START_HERE.md`](START_HERE.md) first.** This program is fully
> self-contained — all 56 lessons, per-day exercise scratchpads, self-assessment
> rubrics, and runnable/tested Python are on disk. No AI assistant required.

## Philosophy

We never jump from requirements to code. Every problem follows:

```
Requirements → Use Cases → Entities → Responsibilities → Relationships
→ Interfaces → Class Diagram → Interactions → Patterns (only if justified)
→ Python → Tests → Concurrency → Trade-offs
```

Design patterns are introduced **only when a real design problem demands one** — never as vocabulary to memorize. The goal is to design a system you have **never seen before**.

## Folder structure

```
prep_docs/
├── README.md              # this file
├── START_HERE.md          # how to self-drive the program without a mentor
├── ROADMAP.md             # 8-week high-level plan
├── SELF_ASSESSMENT.md     # grade your own answers (replaces live critique)
├── DESIGN_JOURNAL.md      # decisions, mistakes, weak areas (updated each session)
├── PROGRESS.md            # day-by-day checklist + Definition of Done
├── MOCK_INTERVIEW_RUBRIC.md  # timed phases + 12-axis scoring
├── code/                  # 52 runnable, tested modules + run_all.py (no deps)
├── week1_foundations/            # days 01–07 (+ exercises/ scratchpads)
├── week2_solid_first_problems/   # days 08–14 (+ exercises/)
├── week3_patterns/               # days 15–21 (+ exercises/)
├── week4_intermediate_concurrency/  # days 22–28 (+ exercises/)
├── week5_command_interactions/   # days 29–35 (+ exercises/)
├── week6_advanced_domains/       # days 36–42 (+ exercises/)
├── week7_platforms/              # days 43–49 (+ exercises/)
└── week8_system_ood_mocks/       # days 50–56 (+ exercises/)
```

## Solution reveal convention

Every day file is complete, but worked solutions and final code live inside a
collapsed `<details>` block labeled **"SOLUTION — open only after attempting."**
This keeps the design-first flow: reason first, reveal second.

## How to drive the program

This program is now **self-driving** — see [`START_HERE.md`](START_HERE.md) for the full
daily loop. In short:

1. Read the day's lesson (Objective → Mental Model → Concept).
2. Attempt the Guided Reasoning in the matching `exercises/dayNN_*.md` scratchpad —
   **before** opening the collapsed solution.
3. Reveal the solution, grade yourself with `SELF_ASSESSMENT.md`.
4. Log mistakes in `DESIGN_JOURNAL.md`; update `PROGRESS.md`.
5. Run the code: `python3 code/dayNN_*.py` or `python3 code/run_all.py`.

## How each lesson file works

Each `dayNN_*.md` contains the full lesson. Exercise sections ask **you** to answer
first — write your answers in the matching file under `exercises/`, or just reply in chat.
I critique before revealing solutions.

## Notes / intentional deviations from prep.md

- `prep.md` teaches concurrency in **Go**. Per your request, this program teaches
  concurrency in **Python** (`threading`, `Lock`, `RLock`, `Condition`, `queue`, thread pools).
- You already have working code for: parking_lot, snake_and_ladder, atm, elevator,
  bowling, bookmyshow, a logging service, and design-pattern examples. We will
  critique and level-up that existing code rather than ignore it.
