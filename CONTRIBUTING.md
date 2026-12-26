# Contributing

Thanks for helping improve Skills Hub. This repository collects portable, high-craft skills for AI coding agents. Contributions are welcome when they are specific, tested, and respectful of the project's scope.

By participating, you agree to follow the [Code of Conduct](CODE_OF_CONDUCT.md).

## What belongs here

Good contributions:

- fix a real bug in a skill, installer, or validation script;
- add a well-scoped skill with clear triggers and references;
- improve accessibility, correctness, or clarity;
- add deterministic checks that catch a real class of mistakes;
- update documentation, examples, or attribution.

Please open an issue or a discussion before a large new skill so the scope can be agreed on. Do not add a skill that duplicates an existing one without explaining the difference.

### Issues and AI-assisted reports

- Ground bug reports and skill improvements in an **observed failure**: include the prompt or command, what happened, and (for skill behavior issues) the harness, model, reasoning effort, approximate context fullness, and relevant `SKILL.md` or `references/` line.
- AI-assisted drafts are fine, provided you verify every cited file path, line number, and command output locally before posting and remove speculation.
- Never paste secrets, private URLs, personal data, or unredacted logs into public issues or pull requests.

## Task tracking

[GitHub Issues](https://github.com/snaplyze/skills-hub/issues) is the single source of tasks, plans, audits, coverage matrices, roadmaps, queues, hypotheses, ideas, and progress. Do not add local plan, audit, TODO, roadmap, ledger, or journal files to the repository; keep only durable structural facts, commands, architecture, and release procedures in the documentation tree.

- Use the issue templates and native tracker features: issue types `Task`, `Bug`, and `Feature`; milestones for stages; sub-issues (`--parent`) for decomposition; `blocked-by`/`blocking` or a body line for dependencies; checklists for subtasks.
- Existing labels are the repository's configured set (for example `bug`, `documentation`, `enhancement`, `question`, `security`, `dependencies`, `skill`, `installer`, `frontend-design`, `antigravity`, `opencode`, `workflow-skills`). There are no dedicated priority, `idea`, `hypothesis`, or `blocked` labels, so record `Type:` (`idea`/`hypothesis`/task), `Priority:` (`P0`–`P3`), and `Status:` in the issue title or body (for example `[Hypothesis] ...`, `[Idea] ...`). Do not create or change labels or other repository settings without the maintainer.
- Make each issue self-contained: source (for removed historical files use `git show <sha>:<path>`), evidence, boundaries ("do not touch"), verifiable acceptance, dependencies, and current state (status, commands/results, failed attempts, `BLOCKED` reason, PR/SHA).
- Search open and closed issues before creating a new one; create issues one at a time and do not mention people in issue or PR bodies. Report security vulnerabilities privately via [SECURITY.md](SECURITY.md), not in public issues.
- Closing milestones or applying labels does not trigger a release or deployment. Releases are manual `workflow_dispatch` runs from `main` with a signed tag; see [docs/release-process.md](docs/release-process.md).
- Completed history stays in Git and can be read with `git show <sha>:<path>`; the removal of the legacy local plans and audits is anchored at `94af0930a3236b60232ed4237a3e00165a7d9426`.

## Development setup

Requirements:

- Python 3.12 or newer;
- Bash;
- Node.js 22+ for the pinned Markdown and CSS tools; `make deps` installs the
  hash-locked Python and npm development tools;
- Antigravity (`agy`) or OpenCode (only if you want to test discovery locally).

On PEP 668 externally-managed Python 3.12+ systems (including Ubuntu 24.04), create and activate a virtualenv before running `make deps`:

```bash
python3 -m venv .venv && source .venv/bin/activate
make deps
```

## Validate before opening a pull request

```bash
make validate   # frontmatter, links, anchors, tokens, fixture, installer syntax
make lint       # ruff + markdownlint
make test       # pytest suite, including contrast CLI and negative fixtures
make check      # every required local check, once; this is what CI runs
```

CI runs `make check` and separate CodeQL, Dependency Review, Secret Scan, and
Scorecard workflows. The Link Audit runs on a schedule because external
services are not a required merge gate.

Or run the commands individually:

```bash
python3 scripts/validate.py
ruff check .
ruff format --check .
node_modules/.bin/markdownlint-cli2 "**/*.md"
python3 -m pytest -q
shellcheck -x install/antigravity.sh install/opencode.sh install/lib.sh
./install/antigravity.sh --dry-run --target /tmp/antigravity/skills-hub-check
./install/opencode.sh --dry-run --target /tmp/opencode/skills-hub-check
node_modules/.bin/csstree-validator skills/frontend-design/assets/tokens.css
python3 scripts/check_workflows.py --strict
```

## Skill structure

```text
skills/<skill-id>/
├── SKILL.md          # frontmatter + core workflow
├── LICENSE           # usually MIT
├── references/       # detailed material, loaded on demand
├── assets/           # templates, tokens, fixtures
└── scripts/          # deterministic helpers
```

Rules:

- The directory name is the skill ID: lowercase kebab-case, 1–64 characters.
- `SKILL.md` starts with YAML frontmatter containing `name` (lowercase kebab-case matching the directory name; exposed as `/<name>` in Antigravity), `description`, and `license` (optional: `compatibility`, `allowed-tools`, `metadata`, `disable-model-invocation`).
- The description must explain what the skill does and when to use it. It is the primary trigger; Antigravity and OpenCode also list the skill ID/name before loading the skill.
- Keep skill text unified under the Agent Skills standard (no plugins, hooks, or OpenCode-specific runtime descriptions inside `skills/`; map orchestration cleanly onto standard Antigravity/Agent Skills capabilities so all supported harnesses interpret them consistently).
- Keep `SKILL.md` focused on the workflow. Put depth in `references/` and tell the model when to read each file.
- Use relative paths such as `references/design-direction.md`.
- Use real, tested scripts for measurable checks; do not fake deterministic results.
- Write original text. If you adapt material, add the source and license to `skills/frontend-design/references/sources.md` for `frontend-design` or to `THIRD_PARTY_NOTICES.md` for workflow skills (which also points to `sources.md`).
- Use English for skill content so it stays portable across harnesses.
- Do not include secrets, private URLs, personal data, or generated credentials.

## GitHub Actions

- Pin every action to a full commit SHA with a version comment, for example
  `actions/checkout@<40-char-sha> # v7.0.1`.
- Use GitHub-owned or verified actions. The repository restricts Actions to
  that allowlist, with an explicit exception for OpenSSF Scorecard.
- Keep `permissions` least-privilege and prefer job-level permissions over
  workflow-level write permissions.
- Do not add a workflow that requires repository secrets for fork pull
  requests. External fork workflows require maintainer approval.

## Commit messages

Use Conventional Commits where practical:

```text
feat: add mobile-design skill
fix: correct WCAG target-size guidance
docs: clarify Antigravity and OpenCode installation
chore: update pinned actions
```

Keep commits focused. Squash merge is the only enabled merge method.

## Pull requests

1. Fork the repository and create a branch from `main`.
2. Make the change and run `make check`.
3. Open a pull request with a clear summary, linked tracker issue (when applicable), and test evidence. Keep plans, audits, and progress in the tracker, not in the PR as new repository files.
4. Address review comments and keep the branch up to date.
5. A maintainer merges with squash.

`main` is protected: pull requests are required, required checks must pass, conversations must be resolved, history is linear, and force pushes/deletions are blocked. Direct pushes to `main` are not part of the normal workflow.

## Review criteria

- Does the change solve a real problem?
- Is the skill trigger description accurate and scoped?
- Does the skill load references progressively instead of dumping everything?
- Are accessibility, performance, and responsive claims accurate?
- Are sources and licenses recorded?
- Do the checks pass, and is the evidence real?

## License

By contributing, you agree that your contributions are licensed under the repository's [MIT License](LICENSE).
