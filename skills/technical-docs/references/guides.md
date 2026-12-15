# Task-Oriented Guides

Use this reference from `technical-docs` when writing or auditing how-to guides.

## Structure of a good guide

A guide solves **one concrete user goal** (for example "Rotate a signing key" or "Deploy behind a reverse proxy") for a reader who already knows the basics.

1. **Goal and scope:** open with one sentence naming the exact outcome and when to choose a different approach.
2. **Prerequisites:** list required versions, permissions, files, or prior setup with direct links.
3. **Numbered steps:** one verifiable action per step; put the command or config snippet directly under the sentence that explains why it is needed.
4. **Verification:** show the exact check and expected output proving the task succeeded.
5. **Failure and recovery:** cover the 2–3 most common errors, how to recognize each, and how to roll back safely if a step fails halfway.

## Rules

- Keep conceptual history and exhaustive option tables out of guides — link to **Learn** or **Reference** instead.
- Never hide destructive or irreversible commands inside a wall of steps; isolate them with a warning callout and a dry-run or backup step first.
- Use realistic, domain-meaningful placeholder names (`example.com`, `<target-dir>`) instead of `foo`/`bar`, and never embed real credentials.
- If a guide grows beyond roughly 8–10 steps, split out a prerequisite guide or simplify the workflow itself.
