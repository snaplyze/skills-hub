---
name: test-driven-development
description: "Use when implementing a feature, behavior change, or bugfix that can be expressed as a failing test. Requires red-green-refactor: write a behavioral test, watch it fail for the right reason, write the minimal implementation, then refactor with the suite green. Not for diagnosing unknown-cause bugs before locating root cause (use systematic-debugging), documentation-only, or purely visual changes that cannot be asserted meaningfully."
license: MIT
compatibility: agentskills
---

# Test-Driven Development

## The iron law

Do not write production code without a failing test that demands it, unless the task is impossible to test mechanically and the gap is explicitly reported. Code written before the test is deleted or moved behind a failing test before it is kept.

The three laws:

1. Do not write production code until a failing test exists.
2. Do not write more test than is sufficient to fail.
3. Do not add more production code than the current failing test needs.

## The cycle

1. **Agree on test seams.** Confirm the boundary under test up front — what these **test seams** will catch and what they leave unverified (for example third-party APIs or visual layout). If the suite already has **pre-existing** failures before you start, record them explicitly, keep your new test isolated, never blame existing failures on new code, and never add new regressions.
2. **Red:** write one small test for the next vertical behavior slice (**tracer-bullet** cycle: one test, one thin end-to-end behavior). Run it. It must fail because the behavior is missing, not because the test is broken.
3. **Green:** write the minimum production code that makes that test pass. Do not add unrequested cases.
4. **Refactor:** improve names, duplication, and boundaries while keeping the suite green. Do not change behavior in the refactor.
5. Repeat with the next behavior.

If a new test passes immediately, either the behavior already exists or the test does not exercise it. Determine which before continuing. Keep the inner red-green loop on fast unit or module seams; avoid running slow browser or full end-to-end suites on every red-green step (reserve them for integration or final verification).

## What makes a useful test

- It asserts observable behavior at a stable boundary, not private implementation details.
- It is deterministic, isolated, and fast enough to run during the loop.
- It has a clear name that states the scenario and expected result.
- It covers failure, empty, boundary, and permission behavior where relevant.
- It fails for one understandable reason.
- It does not depend on execution order or shared mutable state.

Use real collaborators when cheap. At external boundaries (network, clock, filesystem, payment, email), prefer **SDK-style** per-operation boundary mocks or lightweight fakes that match the public boundary contract rather than brittle deep spies, and verify interactions only where the interaction itself is the contract. Anchor mocks to recorded fixtures, schemas, or contract tests to prevent **mock drift**.

## Bugfix flow

First reproduce the bug with a failing regression test. Confirm it fails against the current code for the reported reason. Then fix the cause and keep the test. Delete only tests that are proven redundant, not tests that are inconvenient.

## Test quality rules and anti-patterns

- Prefer a few meaningful integration tests over many shallow unit tests that mirror classes.
- Do not chase coverage percentage; cover risks, branches, and failure modes.
- Avoid sleeps, wall-clock dependence, random data without a seed, and brittle snapshots.
- Assert the result and the important side effect through the public interface; avoid asserting the number of internal calls unless that count is the contract.
- Keep fixtures small and local; do not hide setup in a shared mutable fixture.
- **Avoid tautological tests:** never assert only what a mock was configured to return or mirror the implementation formula back at itself.
- **Avoid mock drift:** mocks that ignore real response shapes, errors, or schemas stay green while production breaks; validate boundary mocks against real types, schemas, or contract fixtures.
- **Avoid horizontal slicing:** do not write a whole batch of tests up front or build every layer before wiring one vertical tracer-bullet behavior end to end.
- **Avoid database side-channel verification:** verify persisted outcomes through the public read/query API rather than peeking at internal tables, unless the storage schema itself is the contract.

## Rationalization counters

| Excuse | Counter |
|---|---|
| "This change is too small for a failing test." | Small untested edits still regress; a five-line test takes less time than debugging later. |
| "I will write the tests after the code works." | Tests written afterward mirror implementation details and rarely verify the failure mode. |
| "Deleting this pre-written code is wasteful." | Unverified code is a liability; revert or gate it behind a failing test before keeping it. |
| "The suite is already slow or partially red." | Isolate a fast seam for your red-green loop and record pre-existing failures explicitly. |

## When a test is not feasible

For purely visual, exploratory, or environment-specific work, define a reproducible manual check and record the evidence. Do not pretend a manual check is an automated test. For a legacy area with no seam, add the narrowest characterization test or capture a deterministic fixture first.

## Red flags

- Production code written before the test.
- A test that was never run failing.
- Tests that assert private methods, call order, or log strings instead of behavior.
- A bug fix without a regression test.
- Weakening an assertion to make a green build.
- A suite that only passes in one order or on one machine.

## Handoff

Use `clean-code` for the refactor and `code-review` for the diff. Delivery requires the full suite, not only the new test. If a test cannot be written, get explicit agreement on the substitute and record it as NOT_TESTED.
