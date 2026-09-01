# Exercise Scratchpad — DAY 19 — Vending Machine (Full LLD Problem)

> Lesson: `day19_vending_machine.md`
> Attempt everything here BEFORE opening the lesson's collapsed answer/solution block.
> Grade with `../../SELF_ASSESSMENT.md`; log mistakes in `../../DESIGN_JOURNAL.md`.

---

## Guided Reasoning prompts (from the lesson — full pipeline)

### 5a. Requirements Clarification

Answer these first:

1. What payment types — coins only, notes, cards? Multiple currencies?
2. Does it give change? What if it can't make exact change?
3. How many product slots? Fixed or configurable? Multiple items per slot?
4. What happens on selecting a sold-out item?
5. Can the user cancel and get a refund mid-transaction?
6. Is there an admin/maintenance mode (restock, collect cash)?
7. Concurrency — can two users interact at once? (Usually no — one physical machine.)

### 5b. Entities & Responsibilities

1. List every entity. For each, one line of responsibility.
2. Where does the *state* live — in the machine or in separate state objects?
3. Who owns inventory? Who owns the cash/coin balance?
4. Is change-making (which coins to return for $0.75) a candidate for Strategy?

### 5c. State Machine

1. Enumerate the states. What events cause each transition?
2. What happens to inserted money if the user cancels? If the item is out of stock?
3. Draw the state transition diagram before coding.

---

---

## My design (work the pipeline top-down, no code until class diagram)

**Clarifying questions I'd ask:**


**Use cases:**


**Entities + responsibilities:**


**Relationships (composition/aggregation/association/dependency):**


**Interfaces / abstractions:**


**Class diagram (sketch in text or draw separately):**


**Pattern(s) I'd use and WHY (and which I'd reject):**


---

**One thing I got wrong / must remember:**
