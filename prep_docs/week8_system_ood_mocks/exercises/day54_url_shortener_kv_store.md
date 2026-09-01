# Exercise Scratchpad — Day 54 — URL Shortener + KV Store

> Lesson: `day54_url_shortener_kv_store.md`
> Write your answers BELOW each prompt **before** opening the lesson's
> collapsed "SOLUTION — open only after attempting" block.
> Then grade yourself with `../../SELF_ASSESSMENT.md` and log mistakes in
> `../../DESIGN_JOURNAL.md`.

---

## Guided Reasoning prompts (from the lesson)

Answer before opening the solution.

1. Argue that a URL shortener *is* a KV store plus two concerns. Name the two concerns and why layering beats one monolithic class.
2. TTL expiry: lazy vs active. For a store with 90% of keys expiring in 60s but rarely read again, which strategy bounds memory, and what does the other waste?
3. On the KV `get` path, an entry is present but expired. Walk the exact steps `get` performs and what it returns. Why must `get` be a *writer* here?
4. Expiry and LRU both remove entries. Give a scenario where they'd pick *different* victims, and state the invariant that keeps map and LRU list consistent.
5. Base62 vs base64 for short codes — why base62 (what two characters do you drop and why)? How many codes does 7 chars give?
6. Counter → base62 vs random → base62: compare on (a) code length, (b) predictability/security, (c) collision handling, (d) coordination needed across nodes.
7. Two users request the same long URL. Should they get the same code? Argue both sides (dedup vs privacy) and say what the design must add for dedup.
8. `shorten` with a custom alias is a check-then-act (is it taken? then claim). Give the race for two users claiming the same alias and the fix.
9. Random generator hits a collision. Design the retry loop. When do you lengthen the code, and why is an unbounded retry a bug?
10. Sketch the distributed shortener. How do you gene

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
