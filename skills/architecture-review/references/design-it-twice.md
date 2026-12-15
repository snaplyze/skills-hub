# Design It Twice (Interface Comparison)

Use this reference from `architecture-review` for the top 1–3 structural candidates where the best replacement interface is not immediately obvious.

## Why compare two shapes

The first refactoring shape that comes to mind usually mirrors the existing module layout. Sketching two genuinely distinct caller-facing designs exposes hidden coupling, awkward parameters, and misuse paths before a single line of code is edited.

## Comparison rubric

Produce two concise, realistic caller-facing sketches — **Option A** and **Option B** — that differ in *abstraction boundary* (not cosmetic naming):

- **Option A:** e.g. push state and validation inside one deep stateful/cohesive service or object;
- **Option B:** e.g. split pure functional core + thin imperative shell, or invert the ownership edge between caller and collaborator.

Evaluate both options across five concrete dimensions:

| Dimension | Option A | Option B |
|---|---|---|
| **Caller ergonomics** | Lines and mental model needed at typical call sites | Same |
| **Invariants & misuse resistance** | Which illegal states or call orders become unrepresentable | Same |
| **Test seam & speed** | Fast boundary tests possible without mocking internals | Same |
| **Migration blast radius** | Files/callers touched and whether Expand–Contract is needed | Same |
| **Main tradeoff** | Concrete downside accepted if chosen | Same |

## Rules

- Keep each sketch to signatures and a 5–10 line call-site sample — never write full implementation code during a read-only architecture review.
- Pick one explicit recommendation with its decisive tradeoff, or mark the choice as `Worth exploring` if real ambiguity requires a throwaway spike or user decision first.
