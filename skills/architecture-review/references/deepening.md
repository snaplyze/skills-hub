# Deepening Modules and Evaluating Boundaries

Use this reference from `architecture-review` when evaluating structural candidates in a scoped subsystem.

## Deep vs shallow modules

A **deep module** hides substantial logic, invariants, or coordination behind a small, predictable public surface. A **shallow module** exposes almost as many options, types, or pass-through calls as the work it performs — forcing every caller to understand its internals.

## Diagnostic tests

1. **Deletion Test:** imagine deleting a wrapper, helper class, or intermediate service layer and calling the underlying module directly. If caller clarity stays equal or improves, mark the layer as a strong deletion candidate.
2. **1 adapter = hypothetical seam, 2 adapters = real seam:** an interface or repository abstraction wrapping a single concrete implementation with no genuine external I/O test boundary is speculative indirection. Recommend keeping a direct concrete dependency until two real implementations exist (or an external boundary truly requires an isolated test port).
3. **Focused entry points over mega-barrels:** flag catch-all index re-export files (**mega-barrel** modules) that blur ownership, pull unrelated transitive dependencies into tests, or hide circular imports. Prefer small, purpose-specific entry points.
4. **Co-change structural smells:** combine `git log` co-change evidence with four structural smells:
   - *Shotgun Surgery:* one logical change forces synchronized edits across many scattered files;
   - *Divergent Change:* one file changes repeatedly for unrelated business reasons;
   - *Data Clumps:* the same group of 3+ fields travels together across signatures without a named domain type;
   - *Middle Man:* a class or module mostly forwards calls without adding invariants or simplifying the contract.

## Four-tier dependency deepening

When proposing how to deepen a tangled subsystem, classify each collaborator into four tiers:

1. **Pure in-memory logic** (parsing, state transitions, validation, formatting) — pull inward so it is trivially testable without mocks;
2. **Injected edge boundary / port** (clock, network, filesystem, third-party SDK) — isolate behind a narrow per-operation boundary;
3. **Owned local collaborator** — fold inside the deep module when no external caller needs it independently;
4. **External service or storage** — keep at the outer shell and validate contracts at the boundary.

## Test cleanup rule: "replace, don't layer"

When a proposed deepening collapses shallow internal layers, explicitly plan to **replace, don't layer** unit tests that were tightly coupled to deleted internals: write clear boundary tests covering the same behavioral invariants, then delete redundant internal mock tests instead of stacking new tests on top of brittle old ones.
