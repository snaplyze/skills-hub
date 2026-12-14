"""Structural YAML contract tests for the release workflow ordering and safe trigger."""

from __future__ import annotations

import copy
import re
from pathlib import Path

import pytest
import yaml

from tests._helpers import _tokenize_shell_line
from tests._helpers import active_shell_commands as _active_shell_commands
from tests._helpers import active_shell_text as _active_shell_text
from tests._helpers import active_shell_tokens as _active_shell_tokens

ROOT = Path(__file__).resolve().parents[1]
WORKFLOW = ROOT / ".github" / "workflows" / "release.yml"


def load_workflow() -> dict:
    data = yaml.safe_load(WORKFLOW.read_text(encoding="utf-8"))
    assert isinstance(data, dict)
    return data


def _step_by_name(data: dict, name: str) -> dict:
    for step in data["jobs"]["release"]["steps"]:
        if isinstance(step, dict) and step.get("name") == name:
            return step
    raise AssertionError(f"release workflow is missing step {name!r}")


def assert_release_workflow_contract(data: dict) -> None:
    triggers = data.get("on", data.get(True))
    assert isinstance(triggers, dict) and set(triggers) == {"workflow_dispatch"}
    assert "tag" in triggers["workflow_dispatch"]["inputs"]

    assert data["concurrency"]["cancel-in-progress"] is False

    job = data["jobs"]["release"]
    assert job["if"] == "github.ref == 'refs/heads/main'"
    assert job["environment"]["name"] == "release"

    perms = job.get("permissions", {})
    assert perms.get("actions") == "read"
    assert perms.get("attestations") == "write"
    assert perms.get("checks") == "read"
    assert perms.get("contents") == "write"
    assert perms.get("id-token") == "write"

    names = [step.get("name", "") for step in job["steps"]]
    expected_order = [
        "Validate tag format",
        "Checkout full history",
        "Checkout release gate from main",
        "Verify signed tag",
        "Verify tag commit is on main",
        "Verify required check-runs",
        "Validate tag and extract release notes",
        "Build source archive and SHA-256 checksum",
        "Attest build provenance",
        "Stage Sigstore provenance bundle asset",
        "Create draft release with assets",
    ]
    positions = [names.index(step_name) for step_name in expected_order]
    assert positions == sorted(positions), f"unexpected step ordering: {names}"

    validate_run = _active_shell_text(
        str(_step_by_name(data, "Validate tag format").get("run", ""))
    )
    assert "^v(0|[1-9][0-9]*)\\." in validate_run
    assert "+" not in validate_run

    tag_checkout = _step_by_name(data, "Checkout full history")
    assert str(tag_checkout.get("uses", "")).startswith("actions/checkout@")
    assert tag_checkout.get("with", {}).get("ref") == "refs/tags/${{ inputs.tag }}"
    assert tag_checkout.get("with", {}).get("fetch-depth") == 0
    assert tag_checkout.get("with", {}).get("persist-credentials") is False

    gate_checkout = _step_by_name(data, "Checkout release gate from main")
    assert str(gate_checkout.get("uses", "")).startswith("actions/checkout@")
    assert gate_checkout.get("with", {}).get("ref") == "${{ github.sha }}"
    assert gate_checkout.get("with", {}).get("path") == "gate"
    assert gate_checkout.get("with", {}).get("persist-credentials") is False

    sig_script = str(_step_by_name(data, "Verify signed tag").get("run", ""))
    sig_run = _active_shell_text(sig_script)
    sig_cmds = _active_shell_commands(sig_script)
    assert any(
        cmd[:3] == ["if", "[[", "$(git cat-file -t refs/tags/$TAG)"]
        and "!=" in cmd
        and "tag" in cmd
        for cmd in sig_cmds
    ), "Verify signed tag must reject non-annotated tags"
    assert any(cmd[:5] == ["if", "[[", "$signed_tag", "!=", "$TAG"] for cmd in sig_cmds), (
        "Verify signed tag must reject mismatched embedded tag names"
    )
    assert "--format='%(tag)'" in sig_run
    assert 'target_type="$(git cat-file tag "refs/tags/$TAG"' in sig_run
    assert '$0==""' in sig_run and "/^type /" in sig_run
    assert any(cmd[:5] == ["if", "[[", "$target_type", "!=", "commit"] for cmd in sig_cmds), (
        "Verify signed tag must reject tags not directly targeting a commit"
    )
    assert any(
        cmd[:5] == ["python3", "-I", "-", "$signers", "gate/docs/release-signing/allowed_signers"]
        for cmd in sig_cmds
    ), "Verify signed tag must compare ALLOWED_SIGNERS via isolated python3 -I"
    assert any(
        cmd[0] == "git"
        and "verify-tag" in cmd
        and "--" in cmd
        and "refs/tags/$TAG" in cmd
        and "gpg.format=ssh" in cmd
        for cmd in sig_cmds
    ), "Verify signed tag must run git verify-tag with SSH format"
    else_indices = [idx for idx, cmd in enumerate(sig_cmds) if cmd == ["else"]]
    assert else_indices, "Verify signed tag must keep a fail-closed else branch"
    else_tail = sig_cmds[else_indices[-1] + 1 :]
    fi_pos = else_tail.index(["fi"])
    assert ["exit", "1"] in else_tail[:fi_pos], "Verify signed tag else branch must exit 1"

    ancestry_run = _active_shell_text(
        str(_step_by_name(data, "Verify tag commit is on main").get("run", ""))
    )
    ancestry_tokens = _active_shell_tokens(
        str(_step_by_name(data, "Verify tag commit is on main").get("run", ""))
    )
    assert '"$head_commit" != "$tag_commit"' in ancestry_run
    assert "merge-base" in ancestry_tokens
    assert "--is-ancestor" in ancestry_tokens

    checks_run = _active_shell_text(
        str(_step_by_name(data, "Verify required check-runs").get("run", ""))
    )
    checks_tokens = _active_shell_tokens(
        str(_step_by_name(data, "Verify required check-runs").get("run", ""))
    )
    assert "python3 -I gate/scripts/release_checks.py" in checks_run
    assert "gate/scripts/release_checks.py" in checks_tokens

    notes_run = _active_shell_text(
        str(_step_by_name(data, "Validate tag and extract release notes").get("run", ""))
    )
    notes_tokens = _active_shell_tokens(
        str(_step_by_name(data, "Validate tag and extract release notes").get("run", ""))
    )
    assert 'git show "${TAG_COMMIT}:CHANGELOG.md"' in notes_run
    assert "python3 -I gate/scripts/release_notes.py" in notes_run
    assert "gate/scripts/release_notes.py" in notes_tokens

    archive_script = str(
        _step_by_name(data, "Build source archive and SHA-256 checksum").get("run", "")
    )
    archive_cmds = _active_shell_commands(archive_script)
    assert ["archive=dist/skills-hub-${TAG}.tar.gz"] in archive_cmds
    git_archive = next(
        (cmd for cmd in archive_cmds if len(cmd) >= 2 and cmd[0] == "git" and cmd[1] == "archive"),
        None,
    )
    assert git_archive is not None, "Build archive step must invoke git archive"
    assert "--format=tar.gz" in git_archive
    assert "--prefix=skills-hub-${TAG}/" in git_archive
    o_idx = git_archive.index("-o")
    assert o_idx + 1 < len(git_archive) and git_archive[o_idx + 1] == "$archive"
    assert git_archive[-1] == "$TAG_COMMIT" and "HEAD" not in git_archive
    assert ["cd", "dist"] in archive_cmds
    assert any(
        cmd[0] == "sha256sum"
        and "skills-hub-${TAG}.tar.gz" in cmd
        and cmd[-2:] == [">", "SHA256SUMS"]
        for cmd in archive_cmds
    )
    assert ["test", "-s", "$archive"] in archive_cmds
    assert ["test", "-s", "dist/SHA256SUMS"] in archive_cmds

    attest_step = _step_by_name(data, "Attest build provenance")
    assert str(attest_step.get("uses", "")).startswith("actions/attest-build-provenance@")
    assert (
        attest_step.get("with", {}).get("subject-path")
        == "dist/skills-hub-${{ inputs.tag }}.tar.gz"
    )

    bundle_script = str(
        _step_by_name(data, "Stage Sigstore provenance bundle asset").get("run", "")
    )
    bundle_run = _active_shell_text(bundle_script)
    bundle_cmds = _active_shell_commands(bundle_script)
    assert 'if [[ -z "$BUNDLE_PATH" || ! -s "$BUNDLE_PATH" ]]' in bundle_run, (
        "Sigstore staging must reject empty or missing BUNDLE_PATH with ||"
    )
    guard_idx = next(
        (
            idx
            for idx, cmd in enumerate(bundle_cmds)
            if cmd[:4] == ["if", "[[", "-z", "$BUNDLE_PATH"]
        ),
        None,
    )
    assert guard_idx is not None, "Sigstore staging must guard empty BUNDLE_PATH"
    assert ["fi"] in bundle_cmds[guard_idx:], "Sigstore guard missing closing fi"
    fi_idx = bundle_cmds.index(["fi"], guard_idx)
    assert ["exit", "1"] in bundle_cmds[guard_idx:fi_idx]
    cp_idx = next(
        (
            idx
            for idx, cmd in enumerate(bundle_cmds)
            if cmd[0] == "cp"
            and "$BUNDLE_PATH" in cmd
            and "dist/skills-hub-${TAG}.tar.gz.sigstore.json" in cmd
            and cmd.index("$BUNDLE_PATH") < cmd.index("dist/skills-hub-${TAG}.tar.gz.sigstore.json")
        ),
        None,
    )
    assert cp_idx is not None and cp_idx > fi_idx, (
        "Sigstore staging must copy $BUNDLE_PATH to dist/skills-hub-${TAG}.tar.gz.sigstore.json after guard fi"
    )
    assert ["test", "-s", "dist/skills-hub-${TAG}.tar.gz.sigstore.json"] in bundle_cmds

    create_step = _step_by_name(data, "Create draft release with assets")
    assert create_step.get("env", {}).get("PRERELEASE") == "${{ steps.notes.outputs.prerelease }}"
    create_script = str(create_step.get("run", ""))
    create_run = _active_shell_text(create_script)
    create_cmds = _active_shell_commands(create_script)
    create_tokens = _active_shell_tokens(create_script)

    # Bind required flags to args=(...) (rejecting reassignments) or directly to gh release create.
    args_assigns = list(
        re.finditer(r"(?<![A-Za-z0-9_])args=\(([^)]*)\)", create_run, flags=re.DOTALL)
    )
    assert len(args_assigns) == 1, (
        f"expected a single args=(...) assignment, found {len(args_assigns)}"
    )
    args_tokens = _tokenize_shell_line(" ".join(args_assigns[0].group(1).splitlines()))
    gh_create = next(
        (cmd for cmd in create_cmds if cmd[:3] == ["gh", "release", "create"]),
        None,
    )
    assert gh_create is not None, "Create draft release step must invoke gh release create"
    assert "$TAG" in gh_create
    assert "${args[@]}" in gh_create
    effective_flags = [*args_tokens, *gh_create]
    assert "--draft" in effective_flags
    assert "--verify-tag" in effective_flags
    assert any(
        effective_flags[i : i + 2] == ["--title", "$TAG"] for i in range(len(effective_flags) - 1)
    )
    assert any(
        effective_flags[i : i + 2] == ["--notes-file", "release-notes.md"]
        for i in range(len(effective_flags) - 1)
    )
    assert any(cmd[:5] == ["if", "[[", "$PRERELEASE", "==", "true"] for cmd in create_cmds), (
        'Create draft release step must guard prerelease flags with if [[ "$PRERELEASE" == "true" ]]'
    )
    assert "args+=(--prerelease --latest=false)" in create_run
    assert not any(
        tok == "--latest" or (tok.startswith("--latest=") and tok != "--latest=false")
        for tok in create_tokens
    ), f"Create draft release step must never pass truthy --latest: {create_tokens!r}"
    assert "dist/skills-hub-${TAG}.tar.gz" in gh_create
    assert "dist/SHA256SUMS" in gh_create
    assert "dist/skills-hub-${TAG}.tar.gz.sigstore.json" in gh_create


def test_release_workflow_structural_contract() -> None:
    assert_release_workflow_contract(load_workflow())


def test_comment_only_and_inline_comment_mutations_fail_contract() -> None:
    base = load_workflow()

    # 1. Full-line commenting out --draft must fail.
    no_draft = copy.deepcopy(base)
    create_step = _step_by_name(no_draft, "Create draft release with assets")
    create_step["run"] = create_step["run"].replace("--draft", "# --draft")
    with pytest.raises(AssertionError):
        assert_release_workflow_contract(no_draft)

    # 2. Inline-commenting gate/scripts/release_notes.py must fail.
    inline_notes = copy.deepcopy(base)
    notes_step = _step_by_name(inline_notes, "Validate tag and extract release notes")
    notes_step["run"] = notes_step["run"].replace(
        "python3 -I gate/scripts/release_notes.py \\",
        "python3 -I scripts/release_notes.py # gate/scripts/release_notes.py",
    )
    with pytest.raises(AssertionError):
        assert_release_workflow_contract(inline_notes)

    # 3. Inline-commenting --draft on the gh release create line must fail.
    inline_draft = copy.deepcopy(base)
    c_step = _step_by_name(inline_draft, "Create draft release with assets")
    c_step["run"] = (
        c_step["run"]
        .replace("--draft\n", "")
        .replace('gh release create "$TAG"', 'gh release create "$TAG" # --draft')
    )
    with pytest.raises(AssertionError):
        assert_release_workflow_contract(inline_draft)

    # 4. Dropping attest-build-provenance uses: must fail even if mentioned in comments.
    no_attest = copy.deepcopy(base)
    attest_step = _step_by_name(no_attest, "Attest build provenance")
    attest_step.pop("uses")
    attest_step["run"] = "# actions/attest-build-provenance@deadbeef\necho skipped"
    with pytest.raises(AssertionError):
        assert_release_workflow_contract(no_attest)

    # 5. Dropping -I from any python3 invocation must fail.
    for step_name, old, new in [
        ("Verify signed tag", "python3 -I -", "python3 -"),
        (
            "Verify required check-runs",
            "python3 -I gate/scripts/release_checks.py",
            "python3 gate/scripts/release_checks.py",
        ),
        (
            "Validate tag and extract release notes",
            "python3 -I gate/scripts/release_notes.py",
            "python3 gate/scripts/release_notes.py",
        ),
    ]:
        no_isolated = copy.deepcopy(base)
        step = _step_by_name(no_isolated, step_name)
        assert old in step["run"]
        step["run"] = step["run"].replace(old, new, 1)
        with pytest.raises(AssertionError):
            assert_release_workflow_contract(no_isolated)

    # 6. Commenting out merge-base --is-ancestor or dist/SHA256SUMS must fail.
    no_ancestry = copy.deepcopy(base)
    ancestry_step = _step_by_name(no_ancestry, "Verify tag commit is on main")
    ancestry_step["run"] = ancestry_step["run"].replace(
        'if ! git merge-base --is-ancestor "$tag_commit" refs/remotes/origin/main; then',
        'if false; then # git merge-base --is-ancestor "$tag_commit" refs/remotes/origin/main',
    )
    with pytest.raises(AssertionError):
        assert_release_workflow_contract(no_ancestry)

    no_sums = copy.deepcopy(base)
    release_step = _step_by_name(no_sums, "Create draft release with assets")
    release_step["run"] = release_step["run"].replace(
        "  dist/SHA256SUMS \\\n",
        "  # dist/SHA256SUMS\n",
    )
    with pytest.raises(AssertionError):
        assert_release_workflow_contract(no_sums)

    # 7. Moving gate checkout back to branch ref: main or dropping %(tag) binding must fail.
    moving_gate = copy.deepcopy(base)
    _step_by_name(moving_gate, "Checkout release gate from main")["with"]["ref"] = "main"
    with pytest.raises(AssertionError):
        assert_release_workflow_contract(moving_gate)

    no_tag_binding = copy.deepcopy(base)
    sig_step = _step_by_name(no_tag_binding, "Verify signed tag")
    sig_step["run"] = sig_step["run"].replace(
        'if [[ "$signed_tag" != "$TAG" ]]; then', "if false; then"
    )
    with pytest.raises(AssertionError):
        assert_release_workflow_contract(no_tag_binding)

    # 8. Re-allowing +build metadata in tag format regex (via \+ or [+]) must fail.
    for variant in (r")?(\+[0-9A-Za-z-]+)?$ ]]", r")?([+][0-9A-Za-z-]+)?$ ]]"):
        allow_build = copy.deepcopy(base)
        val_step = _step_by_name(allow_build, "Validate tag format")
        val_step["run"] = val_step["run"].replace(")?$ ]]", variant)
        with pytest.raises(AssertionError):
            assert_release_workflow_contract(allow_build)

    # 9. Removing annotated-tag type guard, breaking awk header stop, or deleting fail-closed else must fail.
    no_annot = copy.deepcopy(base)
    s = _step_by_name(no_annot, "Verify signed tag")
    s["run"] = s["run"].replace(
        'if [[ "$(git cat-file -t "refs/tags/$TAG")" != "tag" ]]; then', "if false; then"
    )
    with pytest.raises(AssertionError):
        assert_release_workflow_contract(no_annot)

    bad_awk = copy.deepcopy(base)
    s = _step_by_name(bad_awk, "Verify signed tag")
    s["run"] = s["run"].replace('$0==""{h=0}', "0{h=0}")
    with pytest.raises(AssertionError):
        assert_release_workflow_contract(bad_awk)

    no_else_exit = copy.deepcopy(base)
    s = _step_by_name(no_else_exit, "Verify signed tag")
    else_idx = s["run"].rindex("else\n")
    s["run"] = s["run"][:else_idx] + "fi\n"
    with pytest.raises(AssertionError):
        assert_release_workflow_contract(no_else_exit)

    # 10. Archiving HEAD instead of $TAG_COMMIT or dropping --prefix must fail.
    archive_head = copy.deepcopy(base)
    a = _step_by_name(archive_head, "Build source archive and SHA-256 checksum")
    a["run"] = a["run"].replace('"$TAG_COMMIT"', "HEAD")
    with pytest.raises(AssertionError):
        assert_release_workflow_contract(archive_head)

    no_prefix = copy.deepcopy(base)
    a = _step_by_name(no_prefix, "Build source archive and SHA-256 checksum")
    a["run"] = a["run"].replace(' --prefix="skills-hub-${TAG}/"', "")
    with pytest.raises(AssertionError):
        assert_release_workflow_contract(no_prefix)

    # 11. Dropping Sigstore bundle guard, weakening || to &&, or dropping copy must fail.
    no_bundle_guard = copy.deepcopy(base)
    b = _step_by_name(no_bundle_guard, "Stage Sigstore provenance bundle asset")
    b["run"] = b["run"].replace(
        'if [[ -z "$BUNDLE_PATH" || ! -s "$BUNDLE_PATH" ]]; then', "if false; then"
    )
    with pytest.raises(AssertionError):
        assert_release_workflow_contract(no_bundle_guard)

    and_bundle_guard = copy.deepcopy(base)
    b = _step_by_name(and_bundle_guard, "Stage Sigstore provenance bundle asset")
    b["run"] = b["run"].replace(" || ", " && ")
    with pytest.raises(AssertionError):
        assert_release_workflow_contract(and_bundle_guard)

    no_bundle_cp = copy.deepcopy(base)
    b = _step_by_name(no_bundle_cp, "Stage Sigstore provenance bundle asset")
    b["run"] = b["run"].replace(
        'cp -- "$BUNDLE_PATH" "dist/skills-hub-${TAG}.tar.gz.sigstore.json"',
        'touch "dist/skills-hub-${TAG}.tar.gz.sigstore.json"',
    )
    with pytest.raises(AssertionError):
        assert_release_workflow_contract(no_bundle_cp)

    # 12. Resetting args=(), dropping "${args[@]}", disabling PRERELEASE guard, or adding truthy --latest must fail.
    reset_args = copy.deepcopy(base)
    c = _step_by_name(reset_args, "Create draft release with assets")
    c["run"] = c["run"].replace('gh release create "$TAG"', 'args=()\ngh release create "$TAG"')
    with pytest.raises(AssertionError):
        assert_release_workflow_contract(reset_args)

    no_args_expansion = copy.deepcopy(base)
    c = _step_by_name(no_args_expansion, "Create draft release with assets")
    c["run"] = c["run"].replace(' "${args[@]}"', "")
    with pytest.raises(AssertionError):
        assert_release_workflow_contract(no_args_expansion)

    no_prerelease_guard = copy.deepcopy(base)
    c = _step_by_name(no_prerelease_guard, "Create draft release with assets")
    c["run"] = c["run"].replace('if [[ "$PRERELEASE" == "true" ]]; then', "if false; then")
    with pytest.raises(AssertionError):
        assert_release_workflow_contract(no_prerelease_guard)

    for bad_latest in ("--latest=true", "--latest=1", "--latest=TRUE", "--latest"):
        forced_latest = copy.deepcopy(base)
        c = _step_by_name(forced_latest, "Create draft release with assets")
        c["run"] = c["run"].replace(
            'gh release create "$TAG"', f'gh release create "$TAG" {bad_latest}'
        )
        with pytest.raises(AssertionError):
            assert_release_workflow_contract(forced_latest)
