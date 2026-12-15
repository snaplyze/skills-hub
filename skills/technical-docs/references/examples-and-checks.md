# Deterministic CI Documentation Checks

Use this reference from `technical-docs` to replace manual doc reviews with repeatable, deterministic checks.

## Five high-value CI checks

Wire the subset that fits the repository's language and tooling:

1. **Compiled / runnable code examples:** extract fenced code examples (or source them from tested fixture files included into docs) and typecheck, compile, or execute them in CI so syntax and API drift break the build immediately.
2. **Bidirectional public-export coverage:** compare the repository's public exports, CLI flags, or schema keys against documented reference entries in both directions — fail on undocumented public surface (not explicitly excluded) and on documented symbols that no longer exist.
3. **Internal cross-link integrity:** verify every relative Markdown link and file path resolves inside the repository and points to an existing target.
4. **Link and heading-anchor validation:** check Markdown links and `#fragment` anchors against real generated heading slugs, plus run scheduled external link audits separately from PR merge gates so third-party outages do not block merges.
5. **URL and anchor redirect manifest:** maintain a machine-checked redirect map for renamed or deleted pages and headings, verifying every redirect source is unique, every destination resolves to a live page and anchor, and no redirect chains or loops exist.

## Audit rule

When recommending a new doc check in a repository, test it against one controlled temporary violation (for example a broken anchor or undocumented flag) to prove the check catches real drift before trusting a green run.
