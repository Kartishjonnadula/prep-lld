# Exercise Scratchpad — Day 22 — LRU Cache: Design Phase

> Lesson: `day22_lru_cache_design.md`
> Write your answers BELOW each prompt **before** opening the lesson's
> collapsed "SOLUTION — open only after attempting" block.
> Then grade yourself with `../../SELF_ASSESSMENT.md` and log mistakes in
> `../../DESIGN_JOURNAL.md`.

---

## Guided Reasoning prompts (from the lesson)

Answer these **before** opening the solution. Write your answers in chat or in `exercises/day22.md`.

1. **Derive, don't recite.** Starting only from "`get` and `put` must be `O(1)` and I must know the least-recently-used item," walk step by step to the hash-map-plus-DLL structure. Where exactly does a single hash map fail? Where does a single list fail?

2. Why must the linked list be **doubly** linked and not singly linked? Give the specific operation that becomes `O(n)` with a singly linked list.

3. `get` on a hit changes state. Name the two structures that get mutated on a single `get` hit. Why does this matter for the "reads are cheap" assumption?

4. What is the **capacity invariant** of the cache? State it as a single sentence that must be true before and after every public operation.

5. `put(key, val)` where `key` already exists: enumerate every step. How many nodes are created? Does capacity change? What breaks if you naively "insert then evict"?

6. Should `EvictionPolicy` be a separate object, or is that over-engineering for LRU alone? Argue both sides. What single future requirement would make the split clearly worth it?

7. `OrderedDict` already does everything. When would you *still* hand-roll the DLL in real production code (not an interview)? Think about language, dependencies, and instrumentation hooks.

8. Sketch the sequence of pointer updates for a `put` t

… (see the full questions in the lesson file)

---

## My answers

_(Write here. Bullet points are fine. Reason first, reveal second.)_




---

## Self-grade (after revealing the solution)

- Requirements clarified?        ⬜ solid  ⬜ partial  ⬜ gap
- Entities / responsibilities?   ⬜ solid  ⬜ partial  ⬜ gap
- Relationships (comp/inherit)?  ⬜ solid  ⬜ partial  ⬜ gap
- Abstraction / interfaces?      ⬜ solid  ⬜ partial  ⬜ gap
- Pattern choice (if any) + why? ⬜ solid  ⬜ partial  ⬜ gap
- Concurrency (if relevant)?     ⬜ solid  ⬜ partial  ⬜ gap
- Trade-offs / alternatives?     ⬜ solid  ⬜ partial  ⬜ gap

**One thing I got wrong / must remember:**
