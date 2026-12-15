---
name: specification
description: Use before non-trivial feature work, redesigns, or ambiguous requests to turn the request into a short, testable specification. Covers users, outcomes, non-goals, constraints, acceptance criteria, assumptions, and open questions. Not for tiny, obvious fixes where the requirement is already concrete.
license: MIT
compatibility: agentskills
---

# Specification

## What this is

A specification is a small agreement about the problem, not a design document and not code. It exists so implementation decisions can be made against a shared target instead of guesswork.

## When to use it

Use it when the request is multi-step, affects other people, changes existing behavior, or leaves a material decision open. For a one-line fix with an obvious expected result, state the intent and proceed.

## Workflow

1. **Read before asking.** Inspect the relevant code, docs, tests, and project conventions. Finish repository fact lookups before sending questions so you never ask what the codebase already answers or park unchecked facts as unverified.
2. **Choose interview vs no-interview synthesis.** When requirements are already supplied in full (for example a prior discovery, transcript, or complete PRD), skip straight to synthesizing the spec and surface only genuine open decisions or assumptions. Otherwise, walk the decision tree in **frontier rounds**:
   - Batch only independent questions whose prerequisites are already settled; never ask downstream questions that depend on an unresolved root choice.
   - Continuously separate **facts** (investigate in the repository/docs yourself) from **decisions** (only the user can resolve) until the user explicitly confirms the final decisions.
   - Give each concrete option a numbered recommendation phrased with **`yes`-polarity** so replying "yes" accepts it directly, alongside concise tradeoffs when material. State non-material defaults as proposals to correct, and never ask permission for routine process steps (reading files or choosing standard paths).
   - If a UI flow, state machine, or interaction tradeoff is hard to settle in abstract prose, pause the interview for a quick throwaway **prototype** detour to make the choices concrete, then fold the settled decision back into the spec.
   - If key answers belong to an external person or team outside this session, follow `references/stakeholder-questionnaire.md` to draft a single-recipient questionnaire before locking those decisions.
3. **Agree on test seams upfront.** Before finalizing acceptance checks, agree on which boundaries automated tests will verify (**test seams**) and what remains manual or unverified, so acceptance criteria stay realistic and checkable.
4. **Separate fog from exclusions and write durable prose.** Keep genuine unresolved ambiguity in `Open questions` (fog to clear now), deliberate exclusions in `Non-goals` (plus anti-goals — what makes the change a failure even if it technically works), and future work in `Deferred` (`V2+`). Describe behaviors, invariants, and interfaces in **durable path-free prose** rather than brittle file paths or line numbers that rot before implementation (inline snippets from an exploratory prototype are the only exception).
5. **Write the spec cleanly:** problem, users and job, observable outcome, non-goals and anti-goals, constraints, approaches (when material), test seams and acceptance checks, review focus, risks, assumptions, deferred (`V2+`) items, and open questions (include only sections that carry real signal).
6. **Make acceptance observable.** Each check should name a command, behavior, screen, API response, or measurable result. Avoid "works well", "clean", and "fast" without a target.
7. **Size and options.** If the work is large, split it into outcomes instead of one giant spec. If the solution space is open, list two or three viable approaches with tradeoffs and a recommendation; do not pretend the first idea is the only option. Keep a short design note in the spec when the choice is material; do not create a hidden design file.
8. **Name the review focus.** List the failure modes or inputs the acceptance does not explicitly cover: empty/large data, retries, permissions, compatibility, migration, and the most likely misuse. Each item should get a test in the plan.
9. **Builder check and playback.** For large or multi-step specs, run a fresh read-only builder check (subagent or self-pass) reporting only ambiguities where a wrong guess would change the plan, and fold them into one consolidated round. Then play back a five-line summary (problem, outcome, non-goals, main constraint, acceptance) and confirm before expensive decisions.
10. **Persist it for multi-step work.** Save to `docs/specs/YYYY-MM-DD-<slug>.md` or the project's existing spec location. Do not create a spec file for a trivial change. If the active agent cannot edit project files (for example in read-only or plan mode), present the complete spec with target path `docs/specs/YYYY-MM-DD-<slug>.md`, do not bypass edit restrictions via shell writes, and hand off to a writable agent to save it. For post-ship changes to an existing spec, write a focused delta spec (`docs/specs/YYYY-MM-DD-<slug>-delta.md`) covering current behavior, new behavior, unchanged invariants, and boundary deltas instead of rewriting the shipped spec.
11. **Hand off.** Use the `implementation-planning` skill when the spec is accepted. Use `systematic-debugging` instead when the task is a defect with unknown cause.

## Spec template

```text
# <feature>
Problem:      the concrete pain or opportunity
Users / job:  who needs what, in what situation
Outcome:      the observable change
Non-goals:    what this deliberately does not change (plus anti-goals)
Deferred:     out-of-scope V2+ backlog items (optional)
Constraints:  compatibility, data, security, performance, design, time
Approaches:   2–3 viable options, tradeoffs, recommendation (when material)
Test seams:   what automated tests will verify vs leave manual/unverified
Acceptance:   checkable conditions, including failure and edge behavior
Review focus: failure modes/inputs not covered explicitly by acceptance
Risks:        concrete failure or migration risks (when real)
Assumptions:  inferred facts and what happens if they are wrong
Open questions: only questions that still change the design
```

## Hard rules

- Do not invent requirements, users, metrics, or constraints. Mark assumptions as assumptions.
- Do not jump to architecture or code before the problem and outcome are clear.
- Preserve existing behavior unless the spec explicitly changes it.
- Keep one outcome per spec; split unrelated outcomes instead of hiding them in one request.
- Do not turn the spec into a task list. Sequencing belongs in `implementation-planning`.
- Do not start planning a material approach choice until the recommendation is accepted or explicitly assumed.
- Do not hardcode fragile repository file paths or line numbers in spec prose (inline snippets from an exploratory prototype are the exception).

## References

- External stakeholder input needed outside the session — `references/stakeholder-questionnaire.md`

## Red flags

- The acceptance section contains no observable check or skips agreeing on test seams.
- A question can be answered by reading the repository, or downstream questions are asked before root choices settle.
- The spec lists a solution but not the problem, or hardcodes brittle file paths instead of durable behavior.
- Non-goals are empty on a change that can affect existing users, or open ambiguity (fog) is mixed into deferred backlog.
- The request is large but the spec has one vague sentence.

## Output

A short spec, assumptions made explicit, and a clear handoff to planning or debugging.
