# Exercise Scratchpad — DAY 5 — SOLID: Single Responsibility Principle

> Lesson: `day05_solid_srp.md`
> Write your answers BELOW each prompt **before** opening the lesson's
> collapsed "SOLUTION — open only after attempting" block.
> Then grade yourself with `../../SELF_ASSESSMENT.md` and log mistakes in
> `../../DESIGN_JOURNAL.md`.

---

## Guided Reasoning prompts (from the lesson)

You inherit this god class:

```python
class UserManager:
    def register(self, email, password): ...        # hashes pw, saves, sends welcome email, logs
    def authenticate(self, email, password): ...     # verifies hash, logs attempt
    def change_password(self, user_id, new_pw): ...  # hashes, saves, logs
    def update_profile(self, user_id, name, bio): ...# saves, logs
    def get_avatar_url(self, user_id): ...
    def send_welcome_email(self, email): ...          # smtp
    def send_password_reset(self, email): ...         # smtp
    def log_event(self, message): ...                 # writes to file
    def _hash(self, pw): ...                           # bcrypt
    def _save(self, user): ...                         # ORM
```

Answer in `exercises/day05_srp.md` or in chat:

1. List the distinct **actors/reasons to change** represented here. Map each method to one.
2. Propose the set of classes you'd extract. For each, one-line responsibility.
3. Where does **password hashing** belong — on the `User` entity, or a separate service?
   Argue it (this is the SRP-vs-encapsulation tension).
4. Show one place where you might be **tempted to over-split**, and why you'd resist.

I'll critique before revealing the refactor.

---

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
