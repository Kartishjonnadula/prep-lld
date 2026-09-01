# Exercise Scratchpad — DAY 17 — Deck of Cards (Full LLD Problem)

> Lesson: `day17_deck_of_cards.md`
> Attempt everything here BEFORE opening the lesson's collapsed answer/solution block.
> Grade with `../../SELF_ASSESSMENT.md`; log mistakes in `../../DESIGN_JOURNAL.md`.

---

## Guided Reasoning prompts (from the lesson — full pipeline)

### 5a. Requirements Clarification

Write down answers to these (before reading the solution):

1. What kinds of cards? Standard 52-card deck only, or also Uno/Tarot/custom decks?
2. Which games must be supported at launch? At least two different ones?
3. Does the system run a full game loop (turns, win detection) or just model the deck?
4. Is there multiplayer? How many players?
5. Do we model betting/wagering?
6. Are jokers included? Configurable?
7. Is shuffling required? What algorithm?

### 5b. Entities & Responsibilities

After your requirements are clear, list:

1. **Every candidate entity** (noun extraction). For each one, one sentence of
   responsibility.
2. **Which entity owns the deck state** (card order, remaining cards)?
3. **Who knows the scoring rules?** Is it the `Card`, the `Hand`, or a separate `GameRule`
   object? What changes across games?
4. **Is `Dealer` a `Player`?** Does it need to be a separate class? Why or why not?

### 5c. Pattern Decisions

1. Rules vary by game and can be swapped → does this sound like Strategy?
2. Building a standard 52-card deck, a Pinochle 48-card deck, or a custom deck → is this
   a factory problem?
3. Dealing cards one-at-a-time from the top → is there a standard interface for this?
   (Hint: `__iter__`.)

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
