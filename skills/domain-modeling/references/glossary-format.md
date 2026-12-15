# Glossary Format and Anti-Bloat Rules

Use this reference when creating or updating `GLOSSARY.md` or `GLOSSARY-MAP.md` from `domain-modeling`.

## Single context vs multi-context

- **Single bounded context:** keep one `GLOSSARY.md` at the repository root (or the project's existing docs root if one is established).
- **Multiple bounded contexts:** when the same word legitimately carries different meanings across subsystems (for example `Account` in Identity vs Billing), create a thin `GLOSSARY-MAP.md` listing each bounded context, its boundary owner/subsystem, key shared translation edges, and the path to each context-local glossary (`docs/glossary/<context>.md` or `<subsystem>/GLOSSARY.md`). Never force conflicting contexts into one fuzzy definition.

## Anti-bloat cap

Every entry must earn its slot. Add a term **only** if at least one holds:

1. It carries a domain-specific meaning narrower or different from everyday English;
2. Two teams, specs, or code modules use different names for the same concept (synonym drift);
3. The same word means different things across bounded contexts (homonym collision);
4. Its invariants or lifecycle states frequently cause bugs when misunderstood.

**Exclude:** everyday words used in their standard sense, language or framework primitives (`middleware`, `controller`, `hook`, `DTO`), and internal helper names. Target **≤ 30–40 terms per single-context glossary**; if a glossary grows past that cap, prune non-domain entries first, then split by bounded context via `GLOSSARY-MAP.md`.

## Single-context `GLOSSARY.md` template

```markdown
# Domain Glossary

Canonical terms for `<domain / bounded context>`. When code symbols still use legacy names, prefer the canonical term in new code and specs and record the alias below.

## Core terms

### <Canonical term>
- **Meaning:** One or two concrete sentences defining the concept and its key invariant.
- **Not to be confused with:** `<nearby term>` (optional — include only when confusion is common).
- **Avoid / legacy aliases:** `<old term>` (note where it still appears in code/DB, if any).
- **Code mapping:** `<Type / module / table concept>` (omit fragile line numbers).

## Naming contradictions

| Verbal / spec term | Code / schema symbol | Conflict type | Settled canonical term / follow-up |
|---|---|---|---|
| `<term>` | `<symbol>` | Synonym / Homonym / Stale | `<canonical term + follow-up note>` |
```

## Multi-context `GLOSSARY-MAP.md` template

```markdown
# Domain Glossary Map

| Bounded context | Scope | Glossary path | Key boundary translations |
|---|---|---|---|
| `<Context A>` | `<responsibility>` | `<path/to/glossary.md>` | `<Context A term> <-> <Context B term>` |
```
