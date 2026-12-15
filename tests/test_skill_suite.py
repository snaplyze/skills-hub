"""Contract tests for the portable Antigravity and OpenCode skill suite."""

from __future__ import annotations

import re
from pathlib import Path

import pytest

from scripts import validate

ROOT = Path(__file__).resolve().parents[1]
SKILLS = ROOT / "skills"

WORKFLOW_SKILLS = frozenset(
    {
        "specification",
        "implementation-planning",
        "autonomous-execution",
        "systematic-debugging",
        "test-driven-development",
        "code-review",
        "delivery",
        "clean-code",
        "skill-authoring",
        "orchestration",
        "domain-modeling",
        "technical-docs",
    }
)

USER_INVOKED_SKILLS = frozenset(
    {
        "architecture-review",
        "retro",
        "session-handoff",
    }
)

ALL_SKILLS = tuple(
    sorted(
        path.name for path in SKILLS.iterdir() if path.is_dir() and (path / "SKILL.md").is_file()
    )
)

WORKFLOW_HEADING_RE = re.compile(
    r"^## (Workflow|Process|The cycle|Design before prose|Decision order|Two modes|"
    r"Evidence before claims|The task loop|Phase 1|Routing matrix).*$",
    re.M,
)
HANDOFF_HEADING_RE = re.compile(r"^## (Handoff|Output|Final gate)", re.M)


def _markdown_docs() -> list[Path]:
    docs = sorted(path for path in ROOT.glob("*.md") if path.is_file() and not path.is_symlink())
    docs_dir = ROOT / "docs"
    if docs_dir.is_dir():
        docs.extend(
            sorted(
                path for path in docs_dir.rglob("*.md") if path.is_file() and not path.is_symlink()
            )
        )
    return docs


TRIGGER_MATRIX = {
    "frontend-design": {
        "positive": "design a distinctive accessible web UI landing page with responsive typography, color tokens, and motion",
        "negative_terms": ("backend-only", "non-ui", "native-only"),
    },
    "specification": {
        "positive": "turn this ambiguous feature request into a testable specification with outcomes, non-goals, and acceptance criteria",
        "negative_terms": ("tiny", "obvious", "concrete"),
    },
    "implementation-planning": {
        "positive": "produce an execution plan after specification with small tasks, exact files, interfaces, and dependencies",
        "negative_terms": ("trivial", "one-step"),
    },
    "autonomous-execution": {
        "positive": "execute the approved implementation plan autonomously with small commits, a visible ledger, and stop conditions",
        "negative_terms": ("planning", "spec discovery", "debugging"),
    },
    "systematic-debugging": {
        "positive": "debug this crash and test failure to isolate root cause with a falsifiable hypothesis and regression test",
        "negative_terms": ("feature work", "guessing"),
    },
    "test-driven-development": {
        "positive": "implement this behavior change with red-green-refactor, a failing behavioral test first, and minimal implementation",
        "negative_terms": ("documentation-only", "purely visual"),
    },
    "code-review": {
        "positive": "request a fresh-context review before merging with P0/P1/P2 findings covering correctness, security, and edge cases",
        "negative_terms": ("performative agreement", "own work"),
    },
    "delivery": {
        "positive": "deliver this verified work through a PR, required checks, no-bypass merge, cleanup, and completion report",
        "negative_terms": ("starting implementation", "unverified"),
    },
    "clean-code": {
        "positive": "refactor existing code for readability, boundaries, duplication, and coupling while preserving behavior",
        "negative_terms": ("new feature", "correctness", "cosmetic"),
    },
    "skill-authoring": {
        "positive": "create a portable agent skill for Antigravity with trigger description, progressive disclosure, baseline-vs-skill evaluation, and pressure tests",
        "negative_terms": ("application documentation", "general agent rules"),
    },
    "orchestration": {
        "positive": "route complex cross-cutting coding work by deciding whether to delegate bounded subagents, run a dynamic workflow, or recommend a built-in Antigravity orchestrator",
        "negative_terms": ("small sequential", "single obvious file"),
    },
    "domain-modeling": {
        "positive": "establish a ubiquitous domain glossary across bounded contexts and write minimal architecture decision records for entity naming",
        "negative_terms": (
            "feature specifications",
            "code-level refactoring",
            "product documentation",
        ),
    },
    "technical-docs": {
        "positive": "design and audit user-facing application documentation with a quick start, learning path, how-to guides, hand-written reference docs, and deterministic documentation checks",
        "negative_terms": (
            "portable agent skills",
            "feature specifications",
            "domain glossaries",
        ),
    },
}

STOPWORDS = frozenset(
    {
        "a",
        "an",
        "and",
        "are",
        "as",
        "at",
        "be",
        "by",
        "do",
        "for",
        "from",
        "in",
        "into",
        "is",
        "it",
        "its",
        "not",
        "of",
        "on",
        "or",
        "that",
        "the",
        "this",
        "to",
        "use",
        "when",
        "where",
        "whether",
        "with",
    }
)


def skill_text(skill_id: str) -> str:
    return (SKILLS / skill_id / "SKILL.md").read_text(encoding="utf-8")


def skill_body(text: str) -> str:
    _, body = validate.parse_frontmatter_text(text)
    return body


def frontmatter(text: str) -> dict:
    data, _ = validate.parse_frontmatter_text(text)
    return data


def _tokens(text: str) -> set[str]:
    return {
        token
        for token in re.findall(r"[a-z0-9][a-z0-9-]*", text.casefold())
        if len(token) >= 2 and token not in STOPWORDS
    }


def _route_score(prompt: str, description: str) -> float:
    lower = description.casefold()
    positive_part, _, negative_part = lower.partition("not for")
    prompt_tokens = _tokens(prompt)
    pos_hits = len(prompt_tokens & _tokens(positive_part))
    neg_hits = len(prompt_tokens & _tokens(negative_part))
    return pos_hits - 1.5 * neg_hits


def test_suite_skills_and_frontmatter() -> None:
    skill_dirs = sorted(path.name for path in SKILLS.iterdir() if path.is_dir())
    assert skill_dirs == list(ALL_SKILLS), "every directory under skills/ must contain SKILL.md"
    discovered = set(ALL_SKILLS)
    assert discovered >= WORKFLOW_SKILLS | USER_INVOKED_SKILLS | {"frontend-design"}
    for skill_id in ALL_SKILLS:
        data = frontmatter(skill_text(skill_id))
        assert data["name"] == skill_id
        assert data["compatibility"] == "agentskills"
        assert data["license"] == "MIT"
        description = data["description"]
        assert 40 <= len(description) <= 1024
        if skill_id in USER_INVOKED_SKILLS:
            assert data.get("disable-model-invocation") is True, (
                f"{skill_id} must set disable-model-invocation: true"
            )
            assert len(description) <= 280, (
                f"user-invoked {skill_id} description should stay concise (<= 280 chars)"
            )
        else:
            assert data.get("disable-model-invocation") is not True, (
                f"model-invoked {skill_id} must not disable model invocation"
            )
        if skill_id in WORKFLOW_SKILLS:
            assert any(
                phrase in description
                for phrase in ("Use when", "Use before", "Use after", "Use to", "Use for")
            ), skill_id


def test_suite_has_workflow_and_handoff() -> None:
    for skill_id in ALL_SKILLS:
        text = skill_text(skill_id)
        assert WORKFLOW_HEADING_RE.search(text), f"{skill_id} missing workflow heading"
        assert HANDOFF_HEADING_RE.search(text), f"{skill_id} missing handoff/output heading"


def workflow_body(text: str) -> str:
    match = WORKFLOW_HEADING_RE.search(text)
    assert match
    start = match.end()
    following = re.search(r"^## ", text[start:], re.M)
    return (text[start : start + following.start()] if following else text[start:]).strip()


def assert_workflow_content(skill_id: str, text: str) -> None:
    assert len(workflow_body(text)) >= 120, f"{skill_id} workflow is too thin"


def test_suite_workflow_sections_have_content() -> None:
    for skill_id in ALL_SKILLS:
        assert_workflow_content(skill_id, skill_text(skill_id))


def test_empty_workflow_body_is_rejected() -> None:
    text = skill_text("orchestration")
    match = WORKFLOW_HEADING_RE.search(text)
    assert match
    start = match.end()
    following = re.search(r"^## ", text[start:], re.M)
    end = start + following.start() if following else len(text)
    mutated = text[:start] + "\n\n" + text[end:]
    with pytest.raises(AssertionError):
        assert_workflow_content("orchestration", mutated)


def test_suite_is_portable_markdown() -> None:
    forbidden = (
        "opencode",
        "sessionid",
        "session.move",
        "worktree_remove",
        "<background-result>",
        "`explore`",
        "`general`",
        "plugin install",
        "bootstrap",
        "session-start",
        "hooks/",
        "~/.claude",
        ".superpowers",
        "docs/superpowers",
    )
    for skill_id in ALL_SKILLS:
        skill_root = SKILLS / skill_id
        assert "Not for" in frontmatter(skill_text(skill_id))["description"], skill_id
        for md_file in sorted(skill_root.rglob("*.md")):
            lowered = md_file.read_text(encoding="utf-8").casefold()
            rel = md_file.relative_to(ROOT)
            for phrase in forbidden:
                assert phrase not in lowered, f"{rel} contains forbidden phrase {phrase!r}"


def test_antigravity_orchestration_contract() -> None:
    text = skill_text("orchestration")
    for required in (
        "invoke_subagent",
        "define_subagent",
        "send_message",
        "manage_subagents",
        "run_workflow",
        "`research`",
        "`browser`",
        "`self`",
        "/swarm",
        "/boost",
        "/teamwork",
    ):
        assert required in text, f"orchestration missing Antigravity primitive {required!r}"


def test_suite_trigger_matrix_and_cross_skill_isolation() -> None:
    model_invoked = set(ALL_SKILLS) - USER_INVOKED_SKILLS
    assert set(TRIGGER_MATRIX) == model_invoked
    descriptions = {
        skill_id: frontmatter(skill_text(skill_id))["description"] for skill_id in model_invoked
    }
    for skill_id in USER_INVOKED_SKILLS:
        data = frontmatter(skill_text(skill_id))
        assert data.get("disable-model-invocation") is True, skill_id
        assert "not for" in data["description"].casefold(), skill_id
    for skill_id, matrix in TRIGGER_MATRIX.items():
        description_cf = descriptions[skill_id].casefold()
        assert "not for" in description_cf, skill_id
        not_for = description_cf.split("not for", 1)[1]
        for term in matrix["negative_terms"]:
            assert term in not_for, (skill_id, "missing negative trigger", term)

        # Cross-skill isolation: skill_id must uniquely rank #1 for its positive prompt.
        scores = {
            candidate: _route_score(matrix["positive"], desc)
            for candidate, desc in descriptions.items()
        }
        best_score = max(scores.values())
        winners = [candidate for candidate, score in scores.items() if score == best_score]
        assert winners == [skill_id], (
            f"prompt for {skill_id!r} routed to {winners!r} instead (scores={scores})"
        )

    # Adversarial boundary routing: verify Not-for penalties isolate competing skills.
    adversarial_cases = (
        (
            "UI visual design audit for responsive color tokens and layout contrast",
            "frontend-design",
            ("code-review", "clean-code"),
        ),
        (
            "diagnose an unknown-cause crash and locate root cause before fixing",
            "systematic-debugging",
            ("test-driven-development", "autonomous-execution"),
        ),
        (
            "execute an approved implementation plan with small commits and a ledger",
            "autonomous-execution",
            ("orchestration", "implementation-planning"),
        ),
        (
            "refactor non-UI backend parser code for cleaner boundaries and lower coupling",
            "clean-code",
            ("frontend-design",),
        ),
        (
            "create a portable agent skill trigger description and baseline-vs-skill evaluation",
            "skill-authoring",
            ("frontend-design", "specification"),
        ),
        (
            "turn an ambiguous feature request into a testable specification with outcomes and non-goals",
            "specification",
            (
                "implementation-planning",
                "autonomous-execution",
                "domain-modeling",
                "technical-docs",
            ),
        ),
        (
            "define ubiquitous domain terminology in a bounded-context glossary and record a minimal ADR",
            "domain-modeling",
            ("specification", "clean-code", "skill-authoring", "technical-docs"),
        ),
        (
            "code-level refactoring of domain naming and coupling across existing internal modules",
            "clean-code",
            ("domain-modeling", "frontend-design"),
        ),
        (
            "write user-facing application documentation with a quick start and hand-written API reference",
            "technical-docs",
            ("skill-authoring", "specification", "domain-modeling"),
        ),
        (
            "author a portable agent skill with trigger descriptions and pressure tests",
            "skill-authoring",
            ("technical-docs", "domain-modeling"),
        ),
    )
    for prompt, expected_winner, competitors in adversarial_cases:
        winner_score = _route_score(prompt, descriptions[expected_winner])
        for competitor in competitors:
            comp_score = _route_score(prompt, descriptions[competitor])
            assert winner_score > comp_score, (
                f"adversarial prompt routed {competitor!r} ({comp_score}) >= "
                f"{expected_winner!r} ({winner_score})"
            )


def test_orchestration_hands_off_approved_plan() -> None:
    text = skill_text("orchestration")
    description = frontmatter(text)["description"].casefold()
    not_for = description.split("not for", 1)[1]
    assert "executing an approved implementation plan" in not_for
    assert "autonomous-execution" in description
    assert "autonomous-execution" in skill_body(text)


def test_suite_handoff_targets_exist() -> None:
    handoffs = {
        "specification": "implementation-planning",
        "implementation-planning": "autonomous-execution",
        "autonomous-execution": "code-review",
        "systematic-debugging": "test-driven-development",
        "test-driven-development": "clean-code",
        "code-review": "delivery",
        "clean-code": "test-driven-development",
    }
    for source, target in handoffs.items():
        assert (SKILLS / target / "SKILL.md").is_file()
        assert f"`{target}`" in skill_text(source)


def test_suite_is_listed_in_readme_and_agents() -> None:
    readme = (ROOT / "README.md").read_text(encoding="utf-8")
    agents = (ROOT / "AGENTS.md").read_text(encoding="utf-8")
    actual = set(ALL_SKILLS)
    listed = set(re.findall(r"\[`([a-z0-9-]+)`\]\(skills/\1/SKILL\.md\)", readme))
    assert listed == actual
    assert f"{len(actual)} portable skills" in readme
    for skill_id in actual:
        assert skill_id in agents


V2_REQUIRED = {
    "specification": (r"\bapproaches:", r"\breview focus:"),
    "implementation-planning": (
        r"\bglobal constraints:",
        r"\breview focus:",
        r"\binterfaces:",
        r"\bconsumes:",
        r"\bproduces:",
        r"docs/plans/",
        r"\bexpected:",
        r"\bcheckpoint\b",
    ),
    "autonomous-execution": (
        r"progress\.md",
        r"^##\s+task briefs\b",
        r"\bruling:",
        r"3-strike",
        r"whole-branch",
        r"^base:",
    ),
    "orchestration": (
        r"independent failure",
        r"one brief",
    ),
    "code-review": (
        r"tests first",
        r"^##\s+five axes\b",
        r"mutation check",
        r"structural remedies",
        r"change size",
    ),
    "delivery": (
        r"evidence required",
        r"post-merge verification",
        r"change summary",
    ),
    "clean-code": (r"scope discipline", r"simplicity check"),
    "skill-authoring": (
        r"^##\s+trigger mining\b",
        r"^baseline \(no skill\):",
        r"^verdict:",
        r"^##\s+repository integration\b",
    ),
}


def v2_contract_errors(skill_id: str, text: str) -> list[str]:
    return [
        pattern
        for pattern in V2_REQUIRED[skill_id]
        if not re.search(pattern, text, re.IGNORECASE | re.MULTILINE)
    ]


def test_v2_planning_and_execution_contracts() -> None:
    for skill_id in V2_REQUIRED:
        errors = v2_contract_errors(skill_id, skill_text(skill_id))
        assert not errors, (skill_id, errors)


def test_v2_contract_mutation_is_detected() -> None:
    text = skill_text("implementation-planning")
    mutated = text.replace("Global constraints:", "")
    assert mutated != text
    assert r"\bglobal constraints:" in v2_contract_errors("implementation-planning", mutated)


def test_v2_state_is_project_local() -> None:
    """Verify plan and ledger paths stay project-local at document level (wrap-independent)."""
    for skill_id in ("implementation-planning", "autonomous-execution", "orchestration"):
        text = skill_text(skill_id)
        assert "docs/plans/" in text, skill_id
    for skill_id in ("autonomous-execution", "orchestration"):
        text = skill_text(skill_id)
        assert "docs/plans/<plan-basename>.progress.md" in text, skill_id
    assert "hooks:" not in skill_text("autonomous-execution")
    assert "Never hide it in a tool-owned directory" in skill_text("autonomous-execution")


def test_docs_test_paths_exist() -> None:
    docs = _markdown_docs()
    assert ROOT / "docs" / "release-signing" / "README.md" in docs
    for path in docs:
        text = path.read_text(encoding="utf-8")
        for relative in set(re.findall(r"`(tests/[^`\s]+\.py)`", text)):
            assert (ROOT / relative).is_file(), (path.relative_to(ROOT), relative)


def test_reserved_skill_ids_match_skill_authoring_doc() -> None:
    text = skill_text("skill-authoring")
    match = re.search(r"bare built-in slash command \(([^)]+)\)", text)
    assert match, "skill-authoring/SKILL.md must list reserved built-in slash commands"
    documented = set(re.findall(r"`([a-z0-9-]+)`", match.group(1)))
    assert len(documented) == 27
    assert documented == validate.RESERVED_SKILL_IDS


def test_aud51_skills_paths_tokens_guardrails_and_portability() -> None:
    # 1. No skill markdown may use `../` backtick paths that bypass LOCAL_REF_RE.
    for md_file in sorted(SKILLS.rglob("*.md")):
        text = md_file.read_text(encoding="utf-8")
        assert not re.search(r"`\.\./", text), f"{md_file.relative_to(ROOT)} uses `../` path"

    # 2. design-system.md layout tokens and contrast summary must match assets/tokens.css.
    tokens_css = (SKILLS / "frontend-design" / "assets" / "tokens.css").read_text(encoding="utf-8")
    design_sys = (SKILLS / "frontend-design" / "references" / "design-system.md").read_text(
        encoding="utf-8"
    )
    for prop in ("--container-2xl", "--gutter", "--measure", "--header-height"):
        css_match = re.search(rf"{re.escape(prop)}:\s*([^;]+);", tokens_css)
        assert css_match, f"missing {prop} in tokens.css"
        expected_val = css_match.group(1).strip()
        doc_matches = re.findall(rf"{re.escape(prop)}:\s*([^;]+);", design_sys)
        assert doc_matches, f"missing {prop} in design-system.md"
        for found in doc_matches:
            assert found.strip() == expected_val, (prop, found.strip(), expected_val)
    assert "64 light/dark pairs and 35 semantic combinations" in design_sys

    # 3. responsive-mobile.md TOC includes Mobile checklist.
    mobile_doc = (SKILLS / "frontend-design" / "references" / "responsive-mobile.md").read_text(
        encoding="utf-8"
    )
    assert "- [Mobile checklist](#mobile-checklist)" in mobile_doc

    # 4. Untrusted-data guardrails & code-review secret-redaction rule.
    for skill_id in ("frontend-design", "orchestration", "code-review"):
        assert "untrusted data" in skill_text(skill_id).casefold(), skill_id
    review_text = skill_text("code-review")
    review_order = review_text.split("## Review order", 1)[1].split("## Five axes", 1)[0]
    receiving_fb = review_text.split("## Receiving feedback", 1)[1].split("## Red flags", 1)[0]
    assert "untrusted data" in review_order.casefold()
    assert "untrusted data" in receiving_fb.casefold()
    assert "`file:line`" in review_order
    assert "without echoing secret values" in review_order

    # 5. Portable orchestration wording & autonomous-execution field sync.
    orch_text = skill_text("orchestration")
    assert "user-global harness configuration" in orch_text
    assert "user-global Antigravity configuration" not in orch_text
    assert "native equivalents" in orch_text

    auto_text = skill_text("autonomous-execution")
    isolation_sec = auto_text.split("## Isolation", 1)[1].split("## Review gate", 1)[0]
    subagents_sec = auto_text.split("## Subagents and parallelism", 1)[1].split(
        "## Stop conditions", 1
    )[0]
    assert "native equivalents" in isolation_sec
    assert "native equivalents" in subagents_sec
    assert "owner/session" in auto_text
    assert "deferred items" in auto_text
    assert "workspace mode (`inherit` | `share` | `branch`)" in auto_text


def test_aud55_cross_skill_workflow_contracts() -> None:
    auto = skill_text("autonomous-execution")
    review = skill_text("code-review")
    plan = skill_text("implementation-planning")
    orch = skill_text("orchestration")
    delivery = skill_text("delivery")

    # 1. No unilateral 'parked' bypass for unresolved P0/P1 findings in review gate.
    review_gate = auto.split("## Review gate", 1)[1].split("## Subagents and parallelism", 1)[0]
    assert "parked" not in review_gate.casefold()
    assert "status: blocked" in review_gate.casefold()
    assert "disproved" in review_gate.casefold()

    # 2. Explicit *.progress.md Git lifecycle aligned across execution, review, and delivery.
    ledger_sec = auto.split("## Ledger", 1)[1].split("## The task loop", 1)[0]
    task_loop_sec = auto.split("## The task loop", 1)[1].split("## Task briefs", 1)[0]
    assert ".git/info/exclude" in ledger_sec
    assert "git status --short" in ledger_sec
    assert "git status --short" in task_loop_sec
    assert "gitignored" in task_loop_sec.casefold()
    review_order = review.split("## Review order", 1)[1].split("## Five axes", 1)[0]
    assert "progress.md" in review_order and "ignored" in review_order.casefold()
    before_pr = delivery.split("## Before the PR", 1)[1].split("## PR content", 1)[0]
    cleanup_sec = delivery.split("## Cleanup", 1)[1].split("## Release handoff", 1)[0]
    assert "progress.md" in before_pr
    assert "progress.md" in cleanup_sec

    # 3. Parent-owned commit vs isolated-workspace subagent landing reconciled.
    step5 = plan.split("Step 5: Commit", 1)[1].split("### T2", 1)[0]
    assert "parent" in step5.casefold()
    assert "local-only" in step5.casefold()
    task_briefs = auto.split("## Task briefs", 1)[1].split("## Rulings and recovery", 1)[0]
    assert "step 5" in task_briefs.casefold()
    assert "local-only" in task_briefs.casefold()
    orch_brief = orch.split("## Brief template", 1)[1].split("## Rules", 1)[0]
    orch_rules = orch.split("## Rules", 1)[1].split("## Loop", 1)[0]
    assert "no git/publication" not in orch_brief.casefold()
    assert "isolated branch" in orch_brief.casefold()
    assert "local-only" in orch_rules.casefold()

    # 4. Delivery preserves autonomous-execution's 'Rulings made' rollup in PR & Change summary.
    pr_content = delivery.split("## PR content", 1)[1].split("## Integration choice", 1)[0]
    change_summary = delivery.split("## Change summary", 1)[1].split("## Cleanup", 1)[0]
    assert "rulings made" in pr_content.casefold()
    assert "cost if wrong" in pr_content.casefold()
    assert "rulings made" in change_summary.casefold()
    assert "cost if wrong" in change_summary.casefold()


def test_aud56_frontend_design_wcag_and_css_contracts() -> None:
    fd = SKILLS / "frontend-design"
    a11y = (fd / "references" / "accessibility.md").read_text(encoding="utf-8")
    design_sys = (fd / "references" / "design-system.md").read_text(encoding="utf-8")
    visual = (fd / "references" / "visual-craft.md").read_text(encoding="utf-8")
    impl = (fd / "references" / "implementation.md").read_text(encoding="utf-8")
    tokens_css = (fd / "assets" / "tokens.css").read_text(encoding="utf-8")

    # 1. WCAG 2.2 SC 2.5.7 requires a single-pointer alternative without dragging (not keyboard-only).
    assert "single-pointer or keyboard alternative" not in a11y.casefold()
    assert "without dragging" in a11y.casefold()
    assert "in addition to keyboard" in a11y.casefold()

    # 2. design-system.md standalone contrast command passes --tokens for all 99 checks.
    assert (
        "--pairs assets/token-contrast-pairs.json --tokens assets/tokens.css --check" in design_sys
    )

    # 3. Placeholder contrast wording aligned with WCAG 1.4.3 (no conditional exception).
    assert "if it conveys information" not in design_sys.casefold()
    assert "if informative" not in visual.casefold()

    # 4. tokens.css prefers-contrast covers dark theme and .skip-link hides via clip-path.
    contrast_media = tokens_css.split("@media (prefers-contrast: more)", 1)[1].split(
        ".visually-hidden", 1
    )[0]
    assert '[data-theme="dark"]' in contrast_media
    skip_link = tokens_css.split(".skip-link {", 1)[1].split(".skip-link:focus", 1)[0]
    assert "inset-block-start: -100%" not in skip_link
    assert "clip-path: inset(50%)" in skip_link

    # 5. implementation.md @starting-style puts transition on base dialog and defines --color-surface.
    starting_sec = impl.split("### `@starting-style`", 1)[1].split("### `prefers-*`", 1)[0]
    assert (
        "dialog {" in starting_sec and "allow-discrete" in starting_sec.split("dialog[open]", 1)[0]
    )
    assert "--ease-standard" not in starting_sec
    assert "--ease-out" in starting_sec
    tailwind_sec = impl.split("## Tailwind CSS", 1)[1].split("### Dark mode", 1)[0]
    assert "--color-surface:" in tailwind_sec


def test_aud62_core_skill_upgrades() -> None:
    # 1. skill-authoring: Two Loads, dual reading-sets.json schema, pointers, Done when:, pruning,
    # anti-recursion, pure-reference stopping bounds, 1-line wrapper & untrusted-input guardrails.
    sa = skill_text("skill-authoring")
    sa_body_cf = skill_body(sa).casefold()
    assert '{"files":' in sa and "limit_bytes" in sa
    for marker in (
        "two loads",
        "disable-model-invocation: true",
        "programmatically call",
        "context pointer",
        "done when:",
        "sprawl",
        "founding-run",
        "anti-recursion",
        "stopping bounds",
        "wrapper",
        "untrusted",
    ):
        assert marker in sa_body_cf, f"skill-authoring missing {marker!r}"

    # 2. specification: frontier rounds, yes-polarity recommendations, continuous facts vs decisions,
    # test seams, path-free prose, no-interview path, fog vs out-of-scope, prototype detour,
    # stakeholder-questionnaire reference + reading-sets.json.
    spec = skill_text("specification")
    spec_cf = spec.casefold()
    spec_workflow_cf = spec.split("## Workflow", 1)[1].split("## Spec template", 1)[0].casefold()
    assert "facts" in spec_workflow_cf and "decisions" in spec_workflow_cf
    for marker in (
        "frontier",
        "`yes`-polarity",
        "no-interview",
        "path-free",
        "deferred:",
        "test seam",
        "prototype",
        "references/stakeholder-questionnaire.md",
    ):
        assert marker in spec_cf, f"specification missing {marker!r}"
    spec_ref = SKILLS / "specification" / "references" / "stakeholder-questionnaire.md"
    spec_manifest = SKILLS / "specification" / "assets" / "reading-sets.json"
    assert spec_ref.is_file()
    assert spec_manifest.is_file()
    assert "single-recipient" in spec_ref.read_text(encoding="utf-8").casefold()

    # 3. systematic-debugging: untrusted data & <REDACTED>, 10-tier feedback-loop ladder,
    # Phase 1 red-command gate, 3-5 ranked hypotheses, Phase 3 stop predicate + handoff,
    # [DEBUG-xxxx], flake amplification, perf-regression, missing seam.
    dbg = skill_text("systematic-debugging")
    dbg_cf = dbg.casefold()
    assert "<REDACTED>" in dbg
    assert "[DEBUG-xxxx]" in dbg
    assert re.search(r"3[–-]5", dbg), "systematic-debugging missing 3-5 ranked hypotheses"
    for marker in (
        "untrusted data",
        "hard gate",
        "feedback-loop",
        "3 falsified",
        "eliminated hypotheses:",
        "flake",
        "profiler",
        "missing seam",
    ):
        assert marker in dbg_cf, f"systematic-debugging missing {marker!r}"

    # 4. orchestration: generalized untrusted-data boundary, phase-boundary context tree,
    # HITL vs AFK rule, upfront read-only exploration notes + frontier dispatch, primary-source brief.
    orch = skill_text("orchestration")
    orch_cf = orch.casefold()
    for marker in (
        "phase boundaries",
        "/clear",
        "/compact",
        "hitl",
        "afk",
        "frontier",
        "primary-source",
    ):
        assert marker in orch_cf, f"orchestration missing {marker!r}"
    rules_sec = orch.split("## Rules", 1)[1].split("## Loop", 1)[0].casefold()
    assert "all subagents" in rules_sec and "untrusted data" in rules_sec

    # 5. frontend-design: third-person description + anti-triggers, reduced-motion delays in CSS & motion.md.
    fd_desc = frontmatter(skill_text("frontend-design"))["description"]
    assert fd_desc.startswith("Use when ")
    tokens_css = (SKILLS / "frontend-design" / "assets" / "tokens.css").read_text(encoding="utf-8")
    motion_md = (SKILLS / "frontend-design" / "references" / "motion.md").read_text(
        encoding="utf-8"
    )
    for label, text in (("tokens.css", tokens_css), ("motion.md", motion_md)):
        rm_block = text.split("@media (prefers-reduced-motion: reduce)", 1)[1].split("}", 1)[0]
        assert "animation-delay: 0ms !important;" in rm_block, label
        assert "transition-delay: 0ms !important;" in rm_block, label

    # 6. THIRD_PARTY_NOTICES.md attributes mattpocock/skills (MIT).
    notices = (ROOT / "THIRD_PARTY_NOTICES.md").read_text(encoding="utf-8")
    assert "https://github.com/mattpocock/skills" in notices
    assert "665a2d0" in notices


def test_aud63_workflow_skill_upgrades() -> None:
    # 1. test-driven-development: anti-patterns (tautological, mock drift, horizontal slicing,
    # DB side-channel), pre-agreed test seams, SDK-style boundary mocks, slow browser/E2E warning,
    # rationalization counters table, and pre-existing red suite rule.
    tdd = skill_text("test-driven-development")
    tdd_cf = tdd.casefold()
    for marker in (
        "tautological",
        "mock drift",
        "horizontal slicing",
        "tracer-bullet",
        "side-channel",
        "test seams",
        "sdk-style",
        "slow browser",
        "rationalization",
        "pre-existing",
    ):
        assert marker in tdd_cf, f"test-driven-development missing {marker!r}"

    # 2. code-review: two-axis report, repo-standards discovery + skip linter-enforced checks,
    # 12 Fowler smells labeled as judgement calls, fail-fast preflight, no-spec skip, convergence.
    cr = skill_text("code-review")
    review_order_cf = cr.split("## Review order", 1)[1].split("## Five axes", 1)[0].casefold()
    remedies_cf = cr.split("## Structural remedies", 1)[1].split("## Change size", 1)[0].casefold()
    receiving_cf = cr.split("## Receiving feedback", 1)[1].split("## Red flags", 1)[0].casefold()
    for marker in (
        "fail-fast",
        "non-empty",
        "untracked",
        "coding_standards.md",
        "linters already enforce",
        "no spec available",
        "two-axis",
    ):
        assert marker in review_order_cf, f"code-review ## Review order missing {marker!r}"
    for marker in ("12 structural smells", "judgement calls", "shotgun surgery", "insider trading"):
        assert marker in remedies_cf, f"code-review ## Structural remedies missing {marker!r}"
    assert "converge" in receiving_cf

    # 3. clean-code: deep modules, Deletion Test, 1-vs-2 adapter rule, 4-tier deepening +
    # "replace, don't layer", Design It Twice, git log churn, focused entry points, structural smells.
    cc = skill_text("clean-code")
    cc_cf = cc.casefold()
    for marker in (
        "deep module",
        "deletion test",
        "1 adapter",
        "2 adapters",
        "dependency tiers",
        "replace, don't layer",
        "design it twice",
        "git log",
        "mega-barrel",
        "data clumps",
        "shotgun surgery",
        "divergent change",
        "middle man",
    ):
        assert marker in cc_cf, f"clean-code missing {marker!r}"

    # 4. implementation-planning: prefactoring-first, Expand-Contract, base-commit falsifiability &
    # demoability, granularity/blocking-edge quiz, context-window sizing, prove-the-rule-bites.
    plan = skill_text("implementation-planning")
    plan_cf = plan.casefold()
    assert re.search(r"expand[–-]contract", plan_cf)
    for marker in (
        "prefactoring",
        "base commit",
        "**demoable** increment",
        "granularity and blocking-edge",
        "context window",
        "prove the rule bites",
    ):
        assert marker in plan_cf, f"implementation-planning missing {marker!r}"

    # 5. autonomous-execution: upfront exploration, dynamic frontier dispatch, self-sync,
    # worktree hazards (gitignored fixtures + refs/stash), fast inner loop, date+SHA pinning,
    # verified vs assumed, temp-dir output redirection.
    auto = skill_text("autonomous-execution")
    ledger_cf = auto.split("## Ledger", 1)[1].split("## The task loop", 1)[0].casefold()
    task_loop_cf = auto.split("## The task loop", 1)[1].split("## Task briefs", 1)[0].casefold()
    recovery_cf = auto.split("## Rulings and recovery", 1)[1].split("## Isolation", 1)[0].casefold()
    isolation_cf = auto.split("## Isolation", 1)[1].split("## Review gate", 1)[0].casefold()
    subagents_cf = (
        auto.split("## Subagents and parallelism", 1)[1]
        .split("## Stop conditions", 1)[0]
        .casefold()
    )
    for marker in ("updated:", "sha:", "verified vs assumed"):
        assert marker in ledger_cf, f"autonomous-execution ## Ledger missing {marker!r}"
    assert "inner loop" in task_loop_cf
    for marker in ("date and commit sha", "`verified` vs `assumed`", "temp directory"):
        assert marker in recovery_cf, (
            f"autonomous-execution ## Rulings and recovery missing {marker!r}"
        )
    for marker in ("worktree hazards", "gitignored fixtures", "refs/stash"):
        assert marker in isolation_cf, f"autonomous-execution ## Isolation missing {marker!r}"
    for marker in ("upfront read-only exploration", "frontier", "self-sync"):
        assert marker in subagents_cf, (
            f"autonomous-execution ## Subagents and parallelism missing {marker!r}"
        )

    # 6. delivery: Merge Danger (one-way vs two-way door + blast radius), Before/After Evidence tiers,
    # optional visual PR summary, primary-source merge-conflict resolution, Friction follow-ups line.
    deliv = skill_text("delivery")
    deliv_cf = deliv.casefold()
    for marker in (
        "merge danger",
        "one-way",
        "two-way",
        "blast radius",
        "before/after",
        "visual pr summary",
        "primary sources",
        "--ours",
        "--theirs",
        "friction / environment follow-ups",
    ):
        assert marker in deliv_cf, f"delivery missing {marker!r}"

    # 7. THIRD_PARTY_NOTICES.md attributes humanlayer/skills (MIT).
    notices = (ROOT / "THIRD_PARTY_NOTICES.md").read_text(encoding="utf-8")
    assert "https://github.com/humanlayer/skills" in notices
    assert "[humanlayer/skills](https://github.com/humanlayer/skills) — MIT" in notices


def test_aud64_domain_modeling_skill() -> None:
    dm_dir = SKILLS / "domain-modeling"
    assert (dm_dir / "SKILL.md").is_file()
    assert (dm_dir / "LICENSE").is_file()
    glossary_ref = dm_dir / "references" / "glossary-format.md"
    adr_ref = dm_dir / "references" / "adr-format.md"
    manifest = dm_dir / "assets" / "reading-sets.json"
    assert glossary_ref.is_file()
    assert adr_ref.is_file()
    assert manifest.is_file()

    text = skill_text("domain-modeling")
    fm = frontmatter(text)
    assert "disable-model-invocation" not in fm or fm["disable-model-invocation"] is False
    body_cf = skill_body(text).casefold()
    for marker in (
        "glossary.md",
        "glossary-map.md",
        "contradiction",
        "three-gate",
        "references/glossary-format.md",
        "references/adr-format.md",
        "untrusted data",
        "credentials",
        "pii",
        "unrequested code edits",
        "`specification`",
        "`clean-code`",
        "`test-driven-development`",
    ):
        assert marker in body_cf, f"domain-modeling SKILL.md body missing {marker!r}"

    glossary_cf = glossary_ref.read_text(encoding="utf-8").casefold()
    for marker in (
        "anti-bloat",
        "bounded context",
        "glossary-map.md",
        "everyday",
        "30–40",
        "naming contradictions",
    ):
        assert marker in glossary_cf, f"glossary-format.md missing {marker!r}"

    adr_cf = adr_ref.read_text(encoding="utf-8").casefold()
    for marker in (
        "existing",
        "house",
        "three gates",
        "reversible",
        "superseded",
        "secrets",
        "pii",
    ):
        assert marker in adr_cf, f"adr-format.md missing {marker!r}"

    notices = (ROOT / "THIRD_PARTY_NOTICES.md").read_text(encoding="utf-8")
    assert "`domain-modeling`" in notices


def test_aud65_technical_docs_skill() -> None:
    import json

    td_dir = SKILLS / "technical-docs"
    assert (td_dir / "SKILL.md").is_file()
    assert (td_dir / "LICENSE").is_file()
    expected_refs = (
        "learn-graph.md",
        "guides.md",
        "reference-coverage.md",
        "examples-and-checks.md",
        "links-and-redirects.md",
        "prose-and-format.md",
    )
    for name in expected_refs:
        assert (td_dir / "references" / name).is_file(), name
    manifest_path = td_dir / "assets" / "reading-sets.json"
    assert manifest_path.is_file()

    text = skill_text("technical-docs")
    fm = frontmatter(text)
    assert "disable-model-invocation" not in fm or fm["disable-model-invocation"] is False
    body_cf = skill_body(text).casefold()
    for name in expected_refs:
        assert f"references/{name}" in body_cf, f"technical-docs SKILL.md missing routing to {name}"
    for marker in (
        "quick start",
        "lightweight readme",
        "zero forward mentions",
        "bidirectional export coverage",
        "not_tested",
        "untrusted data",
        "credentials",
        "without echoing raw values",
        "`domain-modeling`",
        "`skill-authoring`",
        "`code-review`",
        "`delivery`",
    ):
        assert marker in body_cf, f"technical-docs SKILL.md body missing {marker!r}"

    # Verify size budgets: total non-LICENSE skill files <= 15 KiB, every reading set <= 12 KiB.
    total_bytes = sum(
        p.stat().st_size for p in td_dir.rglob("*") if p.is_file() and p.name != "LICENSE"
    )
    assert total_bytes <= 15_360, f"technical-docs exceeds 15 KiB total: {total_bytes} B"
    manifest = json.loads(manifest_path.read_text(encoding="utf-8"))
    for set_name, spec in manifest["sets"].items():
        files = spec["files"] if isinstance(spec, dict) else spec
        set_bytes = sum((td_dir / f).stat().st_size for f in files)
        assert set_bytes <= 12_288, f"reading set {set_name} exceeds 12 KiB: {set_bytes} B"

    # Key reference invariants.
    assert (
        "forward mention"
        in (td_dir / "references" / "learn-graph.md").read_text(encoding="utf-8").casefold()
    )
    guides_cf = (td_dir / "references" / "guides.md").read_text(encoding="utf-8").casefold()
    for marker in ("prerequisites", "verification", "roll back", "warning callout"):
        assert marker in guides_cf, f"guides.md missing {marker!r}"
    assert (
        "bidirectional"
        in (td_dir / "references" / "reference-coverage.md").read_text(encoding="utf-8").casefold()
    )
    checks_cf = (
        (td_dir / "references" / "examples-and-checks.md").read_text(encoding="utf-8").casefold()
    )
    for marker in ("compiled", "bidirectional", "cross-link", "anchor", "redirect"):
        assert marker in checks_cf, f"examples-and-checks.md missing {marker!r}"
    links_cf = (
        (td_dir / "references" / "links-and-redirects.md").read_text(encoding="utf-8").casefold()
    )
    for marker in ("redirect chains", "#heading-anchor", "archived landing"):
        assert marker in links_cf, f"links-and-redirects.md missing {marker!r}"
    prose_cf = (
        (td_dir / "references" / "prose-and-format.md").read_text(encoding="utf-8").casefold()
    )
    for marker in ("prose", "list", "table", "callout", "code"):
        assert marker in prose_cf, f"prose-and-format.md missing {marker!r}"

    notices = (ROOT / "THIRD_PARTY_NOTICES.md").read_text(encoding="utf-8")
    assert "`technical-docs`" in notices


def test_aud66_user_invoked_skills() -> None:
    import json

    # 1. architecture-review: user-invoked, read-only churn-scoped offline Markdown+Mermaid survey,
    # stops cleanly at ranked candidates (Strong / Worth exploring / Speculative), zero CDN.
    ar_dir = SKILLS / "architecture-review"
    for rel in (
        "SKILL.md",
        "LICENSE",
        "references/deepening.md",
        "references/design-it-twice.md",
        "assets/reading-sets.json",
    ):
        assert (ar_dir / rel).is_file(), rel
    ar_text = skill_text("architecture-review")
    assert frontmatter(ar_text).get("disable-model-invocation") is True
    ar_body = skill_body(ar_text).casefold()
    for marker in (
        "read-only",
        "git log",
        "mermaid",
        "strong",
        "worth exploring",
        "speculative",
        "hard stopping bound",
        "never edit",
        "never echo secrets",
        "references/deepening.md",
        "references/design-it-twice.md",
        "untrusted data",
        "`clean-code`",
        "`implementation-planning`",
    ):
        assert marker in ar_body, f"architecture-review body missing {marker!r}"
    for md in ar_dir.rglob("*.md"):
        content_cf = md.read_text(encoding="utf-8").casefold()
        for forbidden_offline in ("http://", "https://", "<script", "cdn.", "unpkg.com"):
            assert forbidden_offline not in content_cf, (md, forbidden_offline)
    deep_cf = (ar_dir / "references" / "deepening.md").read_text(encoding="utf-8").casefold()
    for marker in ("deletion test", "2 adapters", "replace, don't layer", "mega-barrel"):
        assert marker in deep_cf, f"deepening.md missing {marker!r}"
    dit_cf = (ar_dir / "references" / "design-it-twice.md").read_text(encoding="utf-8").casefold()
    for marker in ("option a", "option b", "tradeoff", "misuse"):
        assert marker in dit_cf, f"design-it-twice.md missing {marker!r}"
    ar_manifest = json.loads((ar_dir / "assets" / "reading-sets.json").read_text(encoding="utf-8"))
    for set_name, spec in ar_manifest["sets"].items():
        files = spec["files"] if isinstance(spec, dict) else spec
        assert sum((ar_dir / f).stat().st_size for f in files) <= 32_768, set_name

    # 2. retro: user-invoked, propose-only post-session retrospective citing concrete friction,
    # mechanical -> CI/lint vs judgement -> reviewer standards, navigation pointers, pruning.
    retro_dir = SKILLS / "retro"
    assert (retro_dir / "SKILL.md").is_file()
    assert (retro_dir / "LICENSE").is_file()
    retro_text = skill_text("retro")
    assert frontmatter(retro_text).get("disable-model-invocation") is True
    retro_body = skill_body(retro_text).casefold()
    for marker in (
        "propose-only",
        "concrete",
        "mechanical",
        "judgement",
        "pointer",
        "pruning",
        "confirmation",
        "never modify",
        "redact",
        "user-global",
        "untrusted data",
    ):
        assert marker in retro_body, f"retro body missing {marker!r}"

    # 3. session-handoff: user-invoked, harness-portable dated/SHA-pinned/redacted pointer-only
    # handoff with verified-vs-assumed split, staleness warning, and non-volatile path.
    sh_dir = SKILLS / "session-handoff"
    assert (sh_dir / "SKILL.md").is_file()
    assert (sh_dir / "LICENSE").is_file()
    sh_text = skill_text("session-handoff")
    assert frontmatter(sh_text).get("disable-model-invocation") is True
    sh_body = skill_body(sh_text)
    sh_body_cf = sh_body.casefold()
    assert "<REDACTED>" in sh_body
    for marker in (
        "commit sha",
        "staleness",
        "verified",
        "assumed",
        "pointer-only",
        "/tmp",
        "non-volatile",
        "untrusted data",
    ):
        assert marker in sh_body_cf, f"session-handoff body missing {marker!r}"

    # 4. Two Loads DAG invariant: no other skill programmatically invokes a user-invoked skill.
    for other_id in ALL_SKILLS:
        other_text = skill_text(other_id)
        for uid in USER_INVOKED_SKILLS:
            if other_id == uid:
                continue
            assert f"`{uid}`" not in other_text and f"/{uid}" not in other_text, (
                f"{other_id} must not invoke user-invoked skill {uid}"
            )

    # 5. THIRD_PARTY_NOTICES.md attributes all 3 new user-invoked skills.
    notices = (ROOT / "THIRD_PARTY_NOTICES.md").read_text(encoding="utf-8")
    for skill_id in ("architecture-review", "retro", "session-handoff"):
        assert f"`{skill_id}`" in notices, skill_id
