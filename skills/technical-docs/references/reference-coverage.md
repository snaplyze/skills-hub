# Hand-Written Reference and Export Coverage

Use this reference from `technical-docs` when authoring or auditing API, CLI, configuration, or schema reference pages.

## Why hand-written reference beats raw generated dumps

Auto-generated docstrings or type dumps capture signatures mechanically but miss intent, invariants, error semantics, and safe defaults. Use tooling to **verify completeness**, while keeping user-facing reference prose hand-written and structured around how callers actually use the surface.

## Required shape per public entry

For every public function, endpoint, CLI command, flag, or config field, document:

- **Signature / syntax:** exact name, parameters/flags, types, defaults, and required vs optional markers.
- **Behavior and invariants:** what it guarantees, ordering/idempotency rules, and side effects.
- **Errors and edge cases:** exact exit codes, status codes, or exceptions and what triggers them.
- **Minimal verified example:** smallest complete invocation showing realistic input and output.
- **Version / deprecation note:** when introduced, deprecated, or superseded (only when applicable).

## Bidirectional export coverage

Maintain a **bidirectional** mapping between the codebase's public surface and reference docs:

1. **Code -> Docs:** every exported public symbol, CLI subcommand, flag, or config key appears in reference docs (or an explicit internal/excluded list with rationale).
2. **Docs -> Code:** every symbol, flag, or option documented in reference pages still exists with a matching signature in the current codebase (zero phantom or renamed flags).
