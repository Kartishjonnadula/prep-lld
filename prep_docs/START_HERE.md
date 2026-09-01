# START HERE — How to Use This Program Solo

This program was designed to be mentor-driven, but it is now **fully self-contained**.
You can complete all 56 days without any AI assistant present. This guide replaces the
live mentor with a repeatable self-study loop.

---

## The daily loop (do this every day)

```
1. READ    the day's lesson file, sections: Objective → Mental Model →
           Why This Matters → Concept.   (~15 min)

2. ATTEMPT the "Guided Reasoning" questions.  DO NOT scroll into the
           collapsed "SOLUTION — open only after attempting" block yet.
           Write your answers in the matching exercises/ scratchpad file. (~15–25 min)

3. REVEAL  Expand the SOLUTION block. Compare against your answers. (~15 min)

4. GRADE   Score yourself using SELF_ASSESSMENT.md. Be honest.

5. LOG     Record mistakes + one takeaway in DESIGN_JOURNAL.md.
           Update the Weak-Area Tracker status.

6. MARK    Flip the day to [x] in PROGRESS.md only if you meet the
           Definition of Done (see PROGRESS.md top).

7. RUN     For days with code, run the module (it runs its own tests, no deps):
               python3 code/dayNN_<topic>.py
           Or run everything at once:
               python3 code/run_all.py
           (See code/README.md. 52 of 56 days have code; design-only days don't.)
```

> **The single most important rule:** attempt before you reveal. The value of this
> program is in the reasoning you do in step 2, not in reading the solution in step 3.
> If you read the solution first, you are studying, not training.

---

## The files at the top level

| File | Use it for |
|---|---|
| `START_HERE.md` | This guide. |
| `README.md` | Program overview, folder map, philosophy. |
| `ROADMAP.md` | The 8-week plan and what each week builds. |
| `PROGRESS.md` | Your checklist + Definition of Done. Update daily. |
| `SELF_ASSESSMENT.md` | How to grade your own answers without a mentor. |
| `DESIGN_JOURNAL.md` | Log mistakes + weak areas. Review weekly. |
| `MOCK_INTERVIEW_RUBRIC.md` | Run + score your own mock interviews (Days 28, 35, 42, 49, 55, 56). |
| `weekN_*/dayNN_*.md` | The 56 lessons. |
| `weekN_*/exercises/dayNN_*.md` | Your scratchpad to answer each day's prompts. |
| `code/` | 52 runnable modules + `run_all.py`. No dependencies; see `code/README.md`. |

---

## Weekly loop (every 7 days)

1. Do the review day (Day 7, 14, 21, 28, 35, 42, 49, 56) — each has a quiz +
   design drill with a collapsed answer key.
2. Open `DESIGN_JOURNAL.md`. Read your logged mistakes for the week.
3. Any Weak-Area Tracker row still marked `weak`? Re-do that day's Guided Reasoning
   from scratch (spaced repetition).

---

## How to run a mock interview alone

Days 28, 35, 42, 49, 55, 56 are mocks. Without an interviewer:

1. Set a timer (45 or 60 min) per `MOCK_INTERVIEW_RUBRIC.md` phases.
2. Read ONLY the problem statement at the top of the mock file. Do not scroll down.
3. Talk out loud (or type) through every phase, on the clock.
4. Only after time is up, open the model solution block.
5. Score yourself on all 12 axes. Log the two lowest axes as weak areas.

Tip: record yourself. Playing it back is the closest solo substitute for interviewer feedback.

---

## If you get stuck during Guided Reasoning

Each lesson's Concept section already contains the hint ladder implicitly. Before
revealing the full solution:
- Re-read the "Why This Matters" and "Concept" sections.
- Ask yourself the four owner-questions: *What changes? Who owns this data? Who needs
  to know? What happens if we add another type?*
- Only then reveal.

---

## Order

Follow days in numeric order. Prerequisites are baked into the sequence
(OOP → SOLID → UML → simple LLD → patterns → intermediate → concurrency →
advanced domains → system-level → mocks). Do not skip ahead to problems before their
prerequisite concept days.
