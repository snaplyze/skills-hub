# Changelog

All notable changes to this project are documented here.

The format follows [Keep a Changelog](https://keepachangelog.com/en/1.1.0/),
and this project uses [Semantic Versioning](https://semver.org/spec/v2.0.0.html).

## [Unreleased]

## [1.6.0] - 2026-12-15

### Added

- Five new portable Agent Skills (bringing the hub to **16 portable skills** —
  13 model-invoked plus 3 zero-context user-invoked skills with
  `disable-model-invocation: true`), synthesized in original MIT prose with
  attribution in `THIRD_PARTY_NOTICES.md`:
  - `domain-modeling` (model-invoked): ubiquitous domain glossaries
    (`GLOSSARY.md` / `GLOSSARY-MAP.md` with anti-bloat cap), verbal-vs-code
    contradiction checks, and selective three-gate ADRs respecting existing
    house ADR conventions.
  - `technical-docs` (model-invoked): lightweight README/repo docs audit mode
    and full four-track documentation architecture (Quick starts, Learn DAG
    without forward mentions, Guides, hand-written Reference with bidirectional
    export coverage, 5 deterministic CI doc checks, redirect hygiene, and
    format-choice heuristics).
  - `architecture-review` (user-invoked, `disable-model-invocation: true`):
    bounded, read-only `git log` churn-scoped structural survey producing 100%
    offline Markdown + Mermaid reports and stopping cleanly at ranked
    deepening candidates (`Strong` / `Worth exploring` / `Speculative`).
  - `retro` (user-invoked, `disable-model-invocation: true`): propose-only
    post-session retrospective grounded in concrete observed friction
    (mechanical -> CI checks, judgement -> reviewer standards, navigation
    pointers, rule pruning).
  - `session-handoff` (user-invoked, `disable-model-invocation: true`):
    harness-portable, dated, commit-SHA-pinned, `<REDACTED>`, pointer-only
    handoff note using a user-confirmed non-volatile path instead of `/tmp`.
- CSS Color 4 `oklab()` and `oklch()` parsing/conversion, `--tokens <css>`
  standalone semantic combination resolution (99 WCAG 2.2 AA checks), and
  configurable opaque `--backdrop <color>` (CLI, per-pair, and per-combination
  token/literal support) in `skills/frontend-design/scripts/contrast.py`.
- Decided non-goals registry (`docs/out-of-scope.md`), user-facing
  `"It's working if"` verification tells in `README.md`, optional stakeholder
  questionnaire reference and reading-set manifest under
  `skills/specification/`, and upstream evaluation record in
  `docs/audits/2026-12-14-mattpocock-skills-review.md`.

### Changed

- Upgraded all 11 existing skills with original behavioral synthesis (zero
  verbatim upstream prose copied; all `V2_REQUIRED`, portability, and 32 KiB
  reading budgets preserved):
  - `skill-authoring`: Two Loads (`disable-model-invocation: true` + DAG
    invariant), context-pointer trigger pruning, 3-tier disclosure / sprawl,
    binary `Done when:` predicates, pruning taxonomy, dual `reading-sets.json`
    schema, and anti-recursion / pure-reference / untrusted-input guardrails.
  - `specification`: frontier rounds, numbered `yes`-polarity recommendations,
    continuous facts-vs-decisions split, upfront test seams, durable path-free
    prose, no-interview synthesis, and throwaway prototype detour.
  - `systematic-debugging`: hard Phase 1 red-command gate, 10-tier
    feedback-loop ladder, flake amplification, performance-regression branch,
    `[DEBUG-xxxx]` probes, 3–5 ranked hypotheses, 3-falsified stop predicate +
    structured handoff, missing-seam reporting, and untrusted-data /
    `<REDACTED>` guardrails.
  - `orchestration`: generalized untrusted-data boundary across all subagents,
    phase-boundary context hygiene tree, HITL vs AFK boundary rule, upfront
    read-only exploration + dynamic frontier dispatch, and primary-source
    external research brief.
  - `frontend-design`: third-person trigger description with `non-UI` and
    `native-only` anti-triggers, plus `animation-delay: 0ms !important` and
    `transition-delay: 0ms !important` in `prefers-reduced-motion: reduce`.
  - `test-driven-development`, `code-review`, `clean-code`,
    `implementation-planning`, `autonomous-execution`, and `delivery`:
    seam-first TDD anti-patterns & rationalization counters, fail-fast
    two-axis reviews & 12 judgement smells, deep modules / Deletion Test /
    1-vs-2 adapter rule / Design It Twice, prefactoring & Expand–Contract
    planning, worktree hazards & date/SHA-pinned recovery notes, Merge Danger /
    Before-After evidence / visual PR summary / primary-source conflict
    resolution.
- Reconciled cross-skill workflow contracts (`*.progress.md` Git lifecycle,
  removal of unilateral `parked` bypass on open `P0`/`P1`, parent-commit vs
  isolated-branch rules, and `rulings made` rollup in `delivery`).
- Updated `github/codeql-action` to `v4.39.7`, `actions/setup-node` to `7.2.0`,
  `ruff` to `0.17.7`, restored universal hash-lockfile markers in
  `requirements-dev.txt`, aligned `Makefile` `SHELLCHECK` resolution with
  `$(PYTHON)`, and enhanced issue templates and `CONTRIBUTING.md`.

### Fixed

- Fixed WCAG 2.2 SC 2.5.7 wording (`accessibility.md`), dark-theme
  `prefers-contrast: more` and `.skip-link` (`tokens.css`), `@starting-style`
  and `--color-surface` (`implementation.md`), and fail-closed `contrast.py`
  edge cases (empty pairs, `NaN`/overflowing finite hues and Oklab coordinates,
  `_display_ratio` truncation, incompatible flags, CSS cycle invalidation).
- Fixed `scripts/validate.py` GFM `slug()` inline code span handling and
  masked phantom headings, linearized `scripts/_markdown.py` to strict `O(N)`,
  unified SemVer `+build` rejection across scripts and installer, preserved
  3xx `error.reason` and added `urldefrag` deduplication + explicit
  IPv6/NAT64/CGNAT/6to4/Teredo SSRF blocks in `scripts/check_external_links.py`,
  and caught `(OSError, UnicodeDecodeError)` across all scripts.
- Hardened `install/lib.sh` with a fail-closed `Bash 4.4+` guard, pre-dry-run
  `.skills-hub-backups` and write-tool checks, `wait` on skill discovery
  pipelines, non-commit tag error handling, stray `--list` argument rejection,
  and multiline quoted YAML blank-line folding.
- Eliminated `time.sleep` timing races in `tests/test_external_links.py`,
  repaired broken `CONTRIBUTING.md` link in `.github/PULL_REQUEST_TEMPLATE.md`,
  and expanded test coverage across installer, validator, release, workflow,
  skill-suite, and contrast suites (427 tests, 0 warnings).

### Security

- Made `scripts/release_checks.py` fail closed on missing/invalid `details_url`
  (`run_id is None`) for GitHub Actions check-runs, added live bash matrix
  testing of `.github/workflows/release.yml` `Verify signed tag` (9 scenarios:
  valid baseline plus 8 attack/rejection cases), and hardened heredoc skipping
  and `GIT_*` environment isolation in test helpers.

## [1.5.0] - 2026-11-28

### Added

- Shared CommonMark Markdown preprocessing module (`scripts/_markdown.py`)
  reused across `scripts/validate.py`, `scripts/check_external_links.py`, and
  `scripts/release_notes.py` (compatible with `python3 -I` isolated mode).
- Eight additional WCAG 2.2 AA semantic token combinations in
  `skills/frontend-design/assets/token-contrast-pairs.json`
  (`accent-hover / canvas`, `text / accent-subtle`, `accent / accent-subtle` in
  both themes, `light: accent / surface-sunken`, and
  `dark: border-strong / surface-raised (ui)` — 64 light/dark pairs and 35
  semantic combinations total).
- Reserved built-in slash-command name enforcement (`RESERVED_SKILL_IDS`, 27
  IDs synchronized with `skills/skill-authoring/SKILL.md`) and `theme:` prefix
  enforcement on contrast combinations in `scripts/validate.py`.
- `[tool.ruff.format]` (`ruff format --check .`) enforcement in `Makefile`
  (`lint:` / `make check`), lazy `RUFF` alignment with `$(PYTHON) -m ruff`,
  Keep a Changelog 1.1.0 footer reference links in `CHANGELOG.md`, and
  Dependabot supply-chain `cooldown` rules across `github-actions`, `pip`, and
  `npm`.

### Changed

- Linearize inline Markdown link scanning in `scripts/validate.py`
  (`O(n + K log K)` via sweep-line heap; `243×` faster at `K=3000`), add
  YAML 1.2 boolean handling on `UniqueKeySafeLoader`, enforce stricter
  `allowed-tools`/`reading-sets.json`/`MARKDOWN_SUFFIXES` rules, and remove 9
  dead or redundant symbols.
- Batch filesystem, `tar`, and `git` operations, defer write-tool probes, and
  replace YAML subshells in `install/lib.sh` (`2.5–2.9×` faster `copy` and
  `2.1–2.3×` faster `--list` across 11–61 skills; `2.1–2.6×` faster `--verify`
  across 11–31 skills).
- Synchronize `frontend-design` layout tokens (`--container-2xl`, `--gutter`),
  relative asset paths (`visual-craft.md`), mobile checklist TOC
  (`responsive-mobile.md`), portable orchestration wording, and
  `autonomous-execution` ledger/brief fields across `skills/`.
- Extract shared `tests/_helpers.py` (host-immune Git isolation and
  operator-aware active shell command parser), remove global `validate.ROOT`
  mutations, consolidate installer git templates, and move targeted validator
  unit mutations off full repository copies (`pytest` `2.03×` faster,
  `test_validation.py` `4.14×` faster).

### Fixed

- Tighten `skills/frontend-design/scripts/contrast.py` CSS Color 4 parsing:
  enforce strict ASCII `<number>` and hue regexes, reject 4-argument space
  syntax without `/` and mixed legacy comma units, round `Color.hex()` alpha
  byte (`a=0.999` → `#000000`), and clamp both inputs in `flatten()`.
- Fix Markdown masking edge cases in `scripts/check_external_links.py` and
  `scripts/release_notes.py`, add private-directory ignores to
  `.markdownlint-cli2.jsonc` and `SKIP_DIRS`, and eliminate false-green
  regression tests across external links, release checks, secrets, workflows,
  and validator suites.
- Align `install/lib.sh` `read_description` YAML parsing with `validate.py`,
  warn on `--dry-run` conflicts, and reject empty `--ref ""` and relative
  `XDG_CONFIG_HOME`/`HOME`.

### Security

- Harden `.github/workflows/release.yml` and `scripts/release_checks.py`:
  `python3 -I` on all gate invocations, `gate/` pinned to `${{ github.sha }}`,
  embedded `%(tag)` and `type commit` header binding, `+build` SemVer
  rejection, fail-closed handling for invalid check-run IDs and missing
  workflow `head_sha`, and case-insensitive repository URL matching.
- Fail closed on all semantic `--color-*` tokens and nested/cyclic `var()`
  declarations, and enforce symlink containment before `load_contrast_module`
  (`exec_module`) and across `skills/`, `docs/`, `.github/`, `install/lib.sh`
  (`--list`/`--list --verify`/pre-flight), and `scripts/check_workflows.py`.
- Protect `main` push check-runs from `cancel-in-progress`, add concurrency to
  `dependency-review.yml`, add `curl` retries in `secret-scan.yml`, enforce
  step `uses`/`run` XOR and expanded untrusted write-restricted events in
  `scripts/check_workflows.py`, and add untrusted-data and secret-redaction
  guardrails to `frontend-design`, `orchestration`, and `code-review`.

## [1.4.0] - 2026-11-27

### Added

- First-class **Google Antigravity** support (App, CLI `agy`, IDE, and IDE
  extensions) alongside OpenCode:
  - Global installer `install/antigravity.sh` targeting
    `$HOME/.gemini/config/skills` (shared across Antigravity App, CLI, and IDE)
    with full safety parity via shared `install/lib.sh`.
  - Native Antigravity orchestration guide (`docs/antigravity-orchestration.md`)
    covering `invoke_subagent`, `define_subagent`, `send_message`,
    `manage_subagents`, built-in `research`/`browser`/`self` subagents,
    `branch`/`share` workspace isolation, Dynamic Workflows (`run_workflow`),
    and user-invoked `/swarm`, `/boost`, and `/teamwork`.
  - Agent Skills open-standard frontmatter enforcement in `scripts/validate.py`
    (lowercase kebab-case `name` matching directory ID, `compatibility` ≤ 500
    chars, `allowed-tools`, and `dict[str, str]` `metadata` checks while
    preserving OpenCode V2 `metadata.opencode/autoinvoke` validation).

### Changed

- Unify all 11 skills under the Agent Skills open standard (`name` matching
  directory ID, `compatibility: agentskills`) and remove OpenCode-specific
  runtime descriptions from `skills/` so Antigravity and OpenCode interpret
  every skill consistently.
- Adapt `orchestration`, `autonomous-execution`, `code-review`, `delivery`,
  `skill-authoring`, `frontend-design`, and `systematic-debugging` for native
  Antigravity subagents, workflows, `/browser`, `/diff`, `/compact`, `/boost`,
  and headless `agy -p ... --output-format json`.
- Factor shared installer logic into `install/lib.sh`, update `Makefile` with
  `install-antigravity`, `install-opencode`, dual `shellcheck -x`, and dual
  `dry-run`, and update repository docs, `AGENTS.md`, and issue/PR templates
  for both Antigravity and OpenCode.
- Refresh repository presentation and documentation: `README.md` hero, quick
  start, Mermaid workflow diagram, orchestration summary, and documentation
  index; cross-linked orchestration guides (`docs/antigravity-orchestration.md`
  and `docs/opencode-orchestration.md`); updated GitHub repository description,
  topics, and harness labels.

### Security

- Ignore `.gemini/` in `.gitignore` and exclude `.gemini` in both installers'
  copy mode; reject symlinked `install/` directories and installer scripts in
  `scripts/validate.py` and wrapper scripts.

## [1.3.0] - 2026-11-26

### Added

- OpenCode V2 frontmatter support (`metadata`, `disable-model-invocation`) and
  strict duplicate-key YAML parsing (`UniqueKeySafeLoader`) in
  `scripts/validate.py`, plus generalized `assets/reading-sets.json` support for
  any skill with `references/`.
- CodeQL `Analyze (actions)` workflow analysis alongside `Analyze (python)` and
  `gitleaks` in required `main` branch protection and release check-run gates.
- Sigstore provenance bundle release asset (`skills-hub-<tag>.tar.gz.sigstore.json`)
  for offline `gh attestation verify --bundle` verification.
- Light-theme contrast coverage for `--color-surface-raised` and mandatory
  both-theme (`light` + `dark`) semantic token coverage enforcement in
  `scripts/validate.py`.
- Deterministic SSH-signed tag and `.git`-independent archive fixtures across
  `tests/test_release_signature.py` and `tests/test_release_assets.py`.

### Changed

- Upgrade the 10-skill OpenCode workflow suite (`orchestration`,
  `specification`, `implementation-planning`, `autonomous-execution`,
  `systematic-debugging`, `test-driven-development`, `code-review`, `delivery`,
  `clean-code`, `skill-authoring`) and `docs/opencode-orchestration.md` for
  OpenCode V2 (`v2.4.1`) and Skill Suite v2: project-local `docs/plans/` files,
  unified ledgers/briefs, rulings, bounded review-fix loops, secret-safe diff
  checks, tests-first review, mutation checks, trigger mining, and separated
  cross-skill anti-triggers.
- Update `frontend-design` for Baseline 2026 CSS (`:user-invalid`, `@supports`
  for `animation-timeline: view()`, `<dialog>` `display allow-discrete`),
  Next.js 16 `preload` and React Compiler v1.0, W3C DTCG handoff, verified
  upstream licenses (`Leonxlnx/taste-skill` MIT, WCAG 2.2 = ISO/IEC 40500:2025,
  WAI-ARIA 1.3), and restore `new-page` reading-budget headroom (`31,411 / 32,768 B`).
- Speed up `scripts/validate.py` (`190 -> 73 ms` in-process via single-pass
  parsing and in-process contrast checks), `pytest` (`23.7 -> 9.8 s`, CI
  `validate` `61 -> 20-30 s` by excluding `node_modules` copies and reducing
  subprocess fan-out), `install/opencode.sh` (streaming `tar` scaling), and
  `scripts/check_external_links.py` (pruned `os.walk` + bounded per-host
  concurrency).
- Update pinned development dependencies (`PyYAML 6.0.4`, `ruff 0.17.6`,
  `markdownlint-cli2 0.24.2`) and GitHub Actions (`codeql-action v4.39.5`,
  `dependency-review-action v5.0.1`, `scorecard-action v2.6.0`), drop no-op
  CodeQL `autobuild`, add workflow-skills area to `bug_report.yml`, add
  `#.venv`/`#.playwright-cli` markdownlint exclusions, document OpenCode V2
  discovery/`skills[]`/`permission.skill` in `README.md`, and remove local
  private environment details from public `AGENTS.md`.

### Fixed

- Fix `install/opencode.sh` YAML description parsing for `--list`, reject
  symlinks inside skill trees, harden `--verify` against `.gitignore`d files via
  `git archive`, add pre-flight validation, and document `opencode reload`.
- Fix `skills/frontend-design/scripts/contrast.py` hex/RGB/HSL/non-finite
  parsing bugs and CSS Color 4 angle/unitless support, plus string-aware CSS
  declaration parsing in `scripts/validate.py`.
- Fix workflow-test and skill-suite test fragility with structural YAML/TOML
  and inline-comment-aware shell assertions, wrap-independent ledger checks, and
  cross-skill trigger isolation covering all 11 skills.

### Security

- Resolve Code Scanning alert #13 in `.github/workflows/ci.yml` and harden
  `scripts/check_workflows.py` and `.github/workflows/scorecard.yml`.
- Harden `.github/workflows/release.yml`, `scripts/release_checks.py`, and
  `scripts/release_notes.py`: checkout tags via `refs/tags/...`, execute
  `gate/scripts/release_notes.py` from `main`, verify `RELEASE_TAG_ALLOWED_SIGNERS`
  parity with `gate/docs/release-signing/allowed_signers`, require `gitleaks`
  and `Analyze (actions)` check-runs, and fail closed on timeouts/errors.
- Harden `scripts/check_external_links.py` with strict `http`/`https`-only
  openers, non-global IP/DNS-rebinding socket pinning, bounded redirects without
  unbounded body reads, and `--allow-local` opt-in for loopback testing.
- Enforce path/symlink containment, CommonMark/GFM link extraction, and
  `docs/**` link coverage in `scripts/validate.py`.

## [1.2.0] - 2026-11-15

### Added

- Add a native `orchestration` skill that routes complex work over
  `explore`/`general` subagents without a plugin, hooks, or background
  scheduler.
- Add a compact OpenCode workflow skill suite: specification, implementation
  planning, autonomous execution, systematic debugging, TDD, code review,
  delivery, clean code, and skill authoring. The skills are portable Markdown
  with no hooks or plugin bootstrap.
- Publish the public release-signing trust file and exact tag-verification
  commands.
- Add archive coverage for every skill in the current release tree.

### Changed

- Harden the skill contract tests with trigger matrices, workflow-content
  mutation, documentation path/count guards, and simple-skill validation
  coverage.
- Hand off approved implementation plans from `orchestration` to
  `autonomous-execution`.
- Use one module-scoped server for external-link tests.
- Run required CI with full history and tags so release-signature checks are
  mandatory.
- Compact the plan registry and sync the open audit tasks with the tracker.

## [1.1.0] - 2026-11-15

### Added

- Add `AGENTS.md` with project information for agents and a skills table in
  the README.
- Add a negative-test suite for the validator and contrast CLI, an explicit
  reading-set budget manifest, and deterministic external-link audit.
- Add `scripts/release_notes.py`, release-gate tests, and installer safety
  tests.
- Add a checksum-verified `Secret Scan` workflow and a scheduled Link Audit.
- Add `docs/release-process.md` and `docs/repository-settings.md` with release
  controls, settings evidence, and owner-only actions.
- Add the deterministic `katex` security override and a real release-archive
  checksum test.

### Changed

- Make the OpenCode installer copy by default, add `--verify`/`--ref`, safe
  target canonicalization, atomic installs, backups, and artifact exclusions.
- Gate releases on signed tags, ancestry, required check-runs, changelog
  notes, a protected environment, draft promotion, checksums, and provenance.
- Use hash-locked Python/npm toolchains, Python 3.12, pinned runners, one
  `make check` entry point, and job-scoped Dependency Review permissions.
- Split and trim the frontend-design instruction set into a verified 32 KiB
  reading budget; align references with the starter tokens and canonical
  templates.
- Canonicalize skill attribution in `references/sources.md`; make the root
  notices a pointer.
- Fix AA contrast for semantic text/subtle/accent/border combinations and
  add fixture coverage for every semantic token.
- Use the public clone URL in the README.
- Audit the project and add `docs/plan.md` with prioritized remediation tasks.
- Move Dependency Review's `pull-requests: write` permission to job scope
  (AUD-20).
- Correct README, CONTRIBUTING, and GOVERNANCE claims about local versus CI
  checks, repository layout, prerequisites, and release-note generation.
- Restrict GitHub Actions to GitHub-owned and verified actions with an explicit
  Scorecard allowlist, and require approval for all external fork workflows.
- Document the pinned-action, least-privilege, and allowlist requirements in
  the contribution guide.

## [1.0.1] - 2026-11-14

### Changed

- Moved GitHub Actions write permissions to job scope and kept Scorecard
  results in the OpenSSF dashboard instead of code scanning.
- Added direct links to private vulnerability reporting in the README and
  security policy.

## [1.0.0] - 2026-11-14

### Added

- `frontend-design` skill for OpenCode:
  - subject-grounded visual direction and anti-generic design guidance;
  - design systems, tokens, themes, component contracts, and handoff;
  - UX flows, forms, feedback states, navigation, and research-lite methods;
  - WCAG 2.2 AA accessibility guidance and testing protocol;
  - responsive, mobile, touch, and safe-area patterns;
  - motion design, performance, and reduced-motion guidance;
  - modern CSS, React/Next.js, Tailwind, and implementation guidance;
  - pre-delivery quality gates and severity-based audit templates.
- Dependency-free WCAG contrast checker with alpha compositing, JSON output,
  and CI exit codes.
- Starter light/dark token sheet with 64 audited contrast pairs.
- Design brief, audit report, and token fixtures.
- OpenCode global installer with symlink/copy modes, dry-run, force, and target
  overrides.
- Repository validation, CI, CodeQL, dependency review, and OpenSSF Scorecard
  workflows.
- Contribution guide, code of conduct, security policy, governance, issue
  templates, and pull request template.

[Unreleased]: https://github.com/snaplyze/skills-hub/compare/v1.6.0...HEAD
[1.6.0]: https://github.com/snaplyze/skills-hub/compare/v1.5.0...v1.6.0
[1.5.0]: https://github.com/snaplyze/skills-hub/compare/v1.4.0...v1.5.0
[1.4.0]: https://github.com/snaplyze/skills-hub/compare/v1.3.0...v1.4.0
[1.3.0]: https://github.com/snaplyze/skills-hub/compare/v1.2.0...v1.3.0
[1.2.0]: https://github.com/snaplyze/skills-hub/compare/v1.1.0...v1.2.0
[1.1.0]: https://github.com/snaplyze/skills-hub/compare/v1.0.1...v1.1.0
[1.0.1]: https://github.com/snaplyze/skills-hub/compare/v1.0.0...v1.0.1
[1.0.0]: https://github.com/snaplyze/skills-hub/releases/tag/v1.0.0
