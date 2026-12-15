# Quick Starts and Learn Graph

Use this reference from `technical-docs` when designing onboarding or conceptual learning pages.

## Quick start

One page that takes a first-time user from zero to one visible, meaningful success in under five minutes:

- State exact prerequisites (runtime versions, OS assumptions, required accounts) up front.
- Give copy-pasteable commands with no hidden setup; show the expected output so the reader knows it worked.
- Pick one safe default path instead of branching across every configuration option.
- End with 2–3 next links: one to **Learn** (understand concepts), one to **Guides** (accomplish a real task), and one to **Reference** (look up options).

## Learn DAG (zero forward mentions)

Structure conceptual pages as an explicit directed acyclic graph (DAG) ordered by prerequisite knowledge:

1. **List prerequisites at the top** of each page (or link directly to the preceding lesson).
2. **Enforce zero forward mentions:** do not name, use, or link casually to a concept the reader has not yet encountered in the Learn sequence. If an example genuinely requires a later feature, simplify the example or reorder the graph.
3. **One core concept per page:** explain what problem it solves, show the smallest runnable example, state its main invariant or pitfall, and link to the next node in the graph.
4. **Keep reference exhaustiveness out:** introduce only the 20% of flags or parameters needed to grasp the mental model; link to **Reference** for the full parameter table.
5. **Audit the graph periodically:** walk the sequence as a newcomer and flag every undefined acronym, unintroduced CLI flag, or circular link between lessons.
