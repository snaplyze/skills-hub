# Minimal Architecture Decision Records (ADRs)

Use this reference from `domain-modeling` before proposing or writing an ADR.

## Respect existing house conventions first

Before creating any file, inspect the repository for an existing ADR directory and template (`docs/adr/`, `docs/decisions/`, `adr/`, `.agents/adr/`, or links in `README.md` / `CONTRIBUTING.md`):

- If a house ADR directory and template already exist, **use that exact directory, numbering scheme, status values, and section format** rather than introducing a parallel folder or reformatting existing records.
- Only when no house ADR directory exists, default to `docs/adr/0001-<lowercase-kebab-slug>.md` with the minimal template below.

## The three gates

Write an ADR **only** when the decision passes **all three gates**:

1. **Costly to reverse:** changing course later requires data migration, public API changes, cross-team coordination, or structural rework (not a trivially reversible local choice).
2. **Real tradeoffs:** at least two viable options were weighed and future maintainers would reasonably ask "why did we not choose option B?".
3. **Durable across tasks:** the decision constrains future features, boundaries, or operational behavior beyond a single PR.

If a choice fails any gate, keep the rationale in the PR description, code comment, or implementation plan instead of creating an ADR.

## Minimal ADR template

```markdown
# NNNN — <Short decision title>

- **Status:** Proposed | Accepted | Superseded by NNNN
- **Date:** YYYY-MM-DD

## Context

What problem, constraint, or domain boundary forced a choice now? State verified facts and constraints without padding.

## Decision

One clear paragraph stating what we decided and the exact boundary it governs.

## Alternatives considered

- **<Option B>:** Why it was viable and the concrete reason it was rejected.
- **<Option C>:** Why it was viable and the concrete reason it was rejected.

## Consequences

- **Enables:** concrete capability or simplification gained.
- **Costs / constraints:** tradeoffs, migration work, or limits accepted.
- **Revisit triggers:** observable conditions under which this decision should be reconsidered.
```

## Lifecycle and immutability

- Keep each ADR short (typically under one screen) so maintainers actually read it.
- Never silently edit an accepted ADR to change the decision. When a decision changes, write a new numbered ADR explaining why and update only the prior record's status line to `Superseded by NNNN`.
- Never include secrets, credentials, private URLs, or customer PII in an ADR.
