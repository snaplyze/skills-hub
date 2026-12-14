"""Tests for secret-related .gitignore coverage and Secret Scan workflow policy."""

from __future__ import annotations

import shutil
import subprocess
import tomllib
from collections import deque
from pathlib import Path

import pytest
import yaml

from tests._helpers import (
    ISOLATED_GIT_CONFIG_ARGS,
    active_shell_commands,
    extract_heredoc_specs,
    isolated_git_env,
    strip_shell_comments,
)

ROOT = Path(__file__).resolve().parents[1]
SECRET_SCAN_WORKFLOW = ROOT / ".github" / "workflows" / "secret-scan.yml"

REQUIRED_IGNORED = [
    ".env",
    ".env.local",
    ".env.production",
    "config/.env",
    "private.pem",
    "server.key",
    "certificate.p12",
    "secrets/database.env",
    "credentials",
    "credentials.json",
    "id_rsa",
    "id_ed25519",
    "id_ecdsa",
    "id_dsa",
    ".opencode/config.json",
    ".claude/settings.json",
    ".agents/skills/example.md",
    ".gemini/settings.json",
]

EXISTING_IGNORED = [
    "node_modules/package/index.js",
    ".venv/bin/python",
    ".ruff_cache/data",
    ".pytest_cache/state",
    ".playwright-cli/trace.zip",
    "__pycache__/module.pyc",
]


def _flag_value(cmd: list[str], flag: str) -> str:
    assert flag in cmd, f"missing required flag {flag}"
    idx = cmd.index(flag)
    assert idx + 1 < len(cmd), f"flag {flag} missing argument"
    return cmd[idx + 1]


def _extract_heredoc_body(script: str, target_substring: str) -> str:
    """Extract body of a top-level active (non-comment, non-nested) heredoc writing target_substring."""
    lines = script.splitlines()
    pending: deque[tuple[str, bool, bool, list[str]]] = deque()
    for raw_line in lines:
        if pending:
            delim, strip_tabs, is_target, body = pending[0]
            candidate = raw_line.lstrip("\t") if strip_tabs else raw_line
            if candidate == delim:
                pending.popleft()
                if is_target:
                    return "\n".join(body)
            else:
                body.append(raw_line)
            continue
        cleaned = strip_shell_comments(raw_line).strip()
        if not cleaned:
            continue
        specs = extract_heredoc_specs(cleaned)
        if not specs:
            continue
        is_match = target_substring in cleaned
        for idx, (delim, strip_tabs) in enumerate(specs):
            pending.append((delim, strip_tabs, is_match and idx == 0, []))
    raise AssertionError(f"missing active heredoc writing {target_substring!r}")


def _assert_secret_scan_contract(workflow_text: str) -> None:
    data = yaml.safe_load(workflow_text)
    assert isinstance(data, dict), "secret-scan workflow must be a YAML mapping"
    jobs = data.get("jobs")
    assert isinstance(jobs, dict) and "gitleaks" in jobs
    steps = jobs["gitleaks"].get("steps")
    assert isinstance(steps, list) and steps

    names = [step.get("name", "") for step in steps if isinstance(step, dict)]
    checkout_idx = names.index("Checkout")
    install_idx = names.index("Install gitleaks")
    pin_idx = names.index("Pin trusted scan configuration")
    scan_idx = names.index("Scan repository history")
    assert checkout_idx < install_idx < pin_idx < scan_idx, f"unexpected step order: {names}"

    steps_by_name = {step.get("name"): step for step in steps if isinstance(step, dict)}

    checkout_step = steps_by_name["Checkout"]
    assert str(checkout_step.get("uses", "")).startswith("actions/checkout@")
    checkout_with = checkout_step.get("with", {})
    assert isinstance(checkout_with, dict)
    fetch_depth = checkout_with.get("fetch-depth")
    assert not isinstance(fetch_depth, bool) and fetch_depth == 0, (
        "Checkout must set fetch-depth: 0"
    )
    assert checkout_with.get("persist-credentials") is False, (
        "Checkout must set persist-credentials: false"
    )

    install_step = steps_by_name["Install gitleaks"]
    assert isinstance(install_step.get("run"), str)
    install_commands = active_shell_commands(install_step["run"])
    assert any(
        cmd[0] == "sha256sum" and "--check" in cmd and "--strict" in cmd for cmd in install_commands
    ), "Install gitleaks must verify tarball with sha256sum --check --strict"

    pin_step = steps_by_name["Pin trusted scan configuration"]
    assert isinstance(pin_step.get("run"), str)
    toml_body = _extract_heredoc_body(pin_step["run"], "$RUNNER_TEMP/gitleaks.toml")
    parsed_toml = tomllib.loads(toml_body)
    assert parsed_toml == {"extend": {"useDefault": True}}, (
        f"pinned gitleaks.toml must contain only extend.useDefault = true, got {parsed_toml!r}"
    )
    pin_commands = active_shell_commands(pin_step["run"])
    assert len(pin_commands) == 2, (
        f"Pin step must contain only the pinned gitleaks.toml heredoc and empty gitleaks.ignore creation: {pin_commands!r}"
    )
    toml_cmd, ignore_cmd = pin_commands
    assert (
        len(toml_cmd) >= 5
        and toml_cmd[0] == "cat"
        and ">" in toml_cmd
        and toml_cmd[toml_cmd.index(">") + 1] == "$RUNNER_TEMP/gitleaks.toml"
        and "<<" in toml_cmd
    ), f"Pin step must write $RUNNER_TEMP/gitleaks.toml via cat heredoc: {toml_cmd!r}"
    assert ignore_cmd in (
        [":", ">", "$RUNNER_TEMP/gitleaks.ignore"],
        ["true", ">", "$RUNNER_TEMP/gitleaks.ignore"],
    ), (
        f"Pin step must create an empty $RUNNER_TEMP/gitleaks.ignore outside heredocs: {pin_commands!r}"
    )

    scan_step = steps_by_name["Scan repository history"]
    assert isinstance(scan_step.get("run"), str)
    commands = active_shell_commands(scan_step["run"])
    detect_cmd = next(
        (cmd for cmd in commands if len(cmd) >= 2 and "gitleaks" in cmd[0] and cmd[1] == "detect"),
        None,
    )
    assert detect_cmd is not None, "Scan repository history step must invoke gitleaks detect"
    assert _flag_value(detect_cmd, "--source") == ".", "gitleaks detect must pass --source ."
    assert _flag_value(detect_cmd, "--config") == "$RUNNER_TEMP/gitleaks.toml"
    assert _flag_value(detect_cmd, "--gitleaks-ignore-path") == "$RUNNER_TEMP/gitleaks.ignore"
    assert "--ignore-gitleaks-allow" in detect_cmd, (
        "gitleaks detect must pass --ignore-gitleaks-allow"
    )
    assert "--redact" in detect_cmd, "gitleaks detect must pass --redact"
    assert _flag_value(detect_cmd, "--exit-code") == "1", "gitleaks detect must pass --exit-code 1"


@pytest.fixture(scope="module")
def ignored_set(tmp_path_factory: pytest.TempPathFactory) -> set[str]:
    """Batch-query git check-ignore once for every candidate path in a module repo."""
    base = tmp_path_factory.mktemp("ignore-repo")
    repo = base / "repo"
    repo.mkdir()
    home = base / "home"
    home.mkdir()
    env = isolated_git_env(home=home)
    shutil.copyfile(ROOT / ".gitignore", repo / ".gitignore")
    subprocess.run(
        ["git", *ISOLATED_GIT_CONFIG_ARGS, "init", "--quiet", str(repo)],
        env=env,
        check=True,
        capture_output=True,
        text=True,
    )
    candidates = [*REQUIRED_IGNORED, *EXISTING_IGNORED, ".env.example"]
    result = subprocess.run(
        [
            "git",
            "-C",
            str(repo),
            *ISOLATED_GIT_CONFIG_ARGS,
            "check-ignore",
            "--no-index",
            "--stdin",
        ],
        input="\n".join(candidates) + "\n",
        env=env,
        capture_output=True,
        text=True,
        check=False,
    )
    if result.returncode not in (0, 1):
        raise AssertionError(f"git check-ignore failed: {result.stderr}")
    return set(result.stdout.splitlines())


@pytest.fixture()
def temp_repo(tmp_path: Path) -> tuple[Path, dict[str, str]]:
    """Create a throwaway repository with this project's .gitignore and isolated Git env."""
    repo = tmp_path / "repo"
    repo.mkdir()
    home = tmp_path / "home"
    home.mkdir()
    env = isolated_git_env(home=home)
    shutil.copyfile(ROOT / ".gitignore", repo / ".gitignore")
    subprocess.run(
        ["git", *ISOLATED_GIT_CONFIG_ARGS, "init", "--quiet", str(repo)],
        env=env,
        check=True,
        capture_output=True,
        text=True,
    )
    return repo, env


def create_placeholder(repo: Path, path: str) -> None:
    target = repo / path
    target.parent.mkdir(parents=True, exist_ok=True)
    target.write_text("placeholder\n", encoding="utf-8")


@pytest.mark.parametrize("path", REQUIRED_IGNORED)
def test_secret_path_is_ignored(ignored_set: set[str], path: str) -> None:
    assert path in ignored_set


@pytest.mark.parametrize("path", EXISTING_IGNORED)
def test_existing_ignore_patterns_are_kept(ignored_set: set[str], path: str) -> None:
    assert path in ignored_set


def test_env_example_is_allowed(ignored_set: set[str]) -> None:
    assert ".env.example" not in ignored_set


def test_git_add_does_not_stage_secret_files(temp_repo: tuple[Path, dict[str, str]]) -> None:
    repo, env = temp_repo
    for path in REQUIRED_IGNORED:
        create_placeholder(repo, path)
    create_placeholder(repo, ".env.example")
    create_placeholder(repo, "safe.txt")

    subprocess.run(
        ["git", "-C", str(repo), *ISOLATED_GIT_CONFIG_ARGS, "add", "--all"],
        env=env,
        check=True,
        capture_output=True,
        text=True,
    )
    staged = set(
        subprocess.run(
            ["git", "-C", str(repo), *ISOLATED_GIT_CONFIG_ARGS, "diff", "--cached", "--name-only"],
            env=env,
            check=True,
            capture_output=True,
            text=True,
        ).stdout.splitlines()
    )

    assert {".env.example", "safe.txt"} <= staged
    assert not staged.intersection(REQUIRED_IGNORED)


def test_secret_scan_pins_rules_and_disables_inline_allow() -> None:
    _assert_secret_scan_contract(SECRET_SCAN_WORKFLOW.read_text(encoding="utf-8"))


def test_secret_scan_commented_flags_and_untrusted_config_fail() -> None:
    text = SECRET_SCAN_WORKFLOW.read_text(encoding="utf-8")

    # 1. Commenting out --ignore-gitleaks-allow must fail.
    mutated = "# --ignore-gitleaks-allow\n" + text.replace(
        "            --ignore-gitleaks-allow \\\n", ""
    )
    assert mutated != text
    with pytest.raises(AssertionError, match="--ignore-gitleaks-allow"):
        _assert_secret_scan_contract(mutated)

    # 2. Commenting out useDefault = true inside the TOML heredoc must fail.
    commented_toml = text.replace("useDefault = true", "# useDefault = true")
    with pytest.raises(AssertionError, match="useDefault"):
        _assert_secret_scan_contract(commented_toml)

    # 3. Pointing --config to a PR-controlled repo file instead of $RUNNER_TEMP must fail.
    pr_config = text.replace('"$RUNNER_TEMP/gitleaks.toml"', '".gitleaks.toml"')
    with pytest.raises(AssertionError):
        _assert_secret_scan_contract(pr_config)

    # 4. Dropping fetch-depth: 0, --strict on sha256sum, or --exit-code 1 must fail.
    no_depth = text.replace("          fetch-depth: 0\n", "")
    assert no_depth != text
    with pytest.raises(AssertionError, match="fetch-depth: 0"):
        _assert_secret_scan_contract(no_depth)

    no_strict = text.replace("sha256sum --check --strict", "sha256sum --check")
    assert no_strict != text
    with pytest.raises(AssertionError, match="--strict"):
        _assert_secret_scan_contract(no_strict)

    no_exit_code = text.replace("            --exit-code 1 \\\n", "")
    assert no_exit_code != text
    with pytest.raises(AssertionError, match="--exit-code"):
        _assert_secret_scan_contract(no_exit_code)

    # 5. Adding an [allowlist] section to pinned gitleaks.toml must fail.
    allowlist_toml = text.replace(
        "          useDefault = true\n",
        '          useDefault = true\n          [allowlist]\n          paths = [".*"]\n',
    )
    assert allowlist_toml != text
    with pytest.raises(AssertionError, match="extend"):
        _assert_secret_scan_contract(allowlist_toml)

    # 6. Copying a repo-controlled .gitleaksignore, appending post-creation overrides,
    #    or sneaking an uncommented gitleaks.ignore truncation inside a heredoc body must fail.
    copied_ignore = text.replace(
        '          : > "$RUNNER_TEMP/gitleaks.ignore"\n',
        '          cp .gitleaksignore "$RUNNER_TEMP/gitleaks.ignore"\n',
    )
    assert copied_ignore != text
    with pytest.raises(AssertionError, match="gitleaks.ignore"):
        _assert_secret_scan_contract(copied_ignore)

    post_overwrite_ignore = text.replace(
        '          : > "$RUNNER_TEMP/gitleaks.ignore"\n',
        '          : > "$RUNNER_TEMP/gitleaks.ignore"\n'
        '          cp .gitleaksignore "$RUNNER_TEMP/gitleaks.ignore"\n',
    )
    assert post_overwrite_ignore != text
    with pytest.raises(AssertionError, match="Pin step must contain only"):
        _assert_secret_scan_contract(post_overwrite_ignore)

    post_append_toml = text.replace(
        '          : > "$RUNNER_TEMP/gitleaks.ignore"\n',
        '          : > "$RUNNER_TEMP/gitleaks.ignore"\n'
        '          cat .gitleaks.toml >> "$RUNNER_TEMP/gitleaks.toml"\n',
    )
    assert post_append_toml != text
    with pytest.raises(AssertionError, match="Pin step must contain only"):
        _assert_secret_scan_contract(post_append_toml)

    heredoc_fake_ignore = text.replace(
        '          : > "$RUNNER_TEMP/gitleaks.ignore"\n',
        "          cat > /dev/null <<'NOOP'\n"
        '          : > "$RUNNER_TEMP/gitleaks.ignore"\n'
        "          NOOP\n",
    )
    assert heredoc_fake_ignore != text
    with pytest.raises(AssertionError, match="gitleaks.ignore"):
        _assert_secret_scan_contract(heredoc_fake_ignore)

    # 7. Narrowing --source away from '.' must fail.
    narrowed_source = text.replace("            --source . \\\n", "            --source docs \\\n")
    assert narrowed_source != text
    with pytest.raises(AssertionError, match="--source"):
        _assert_secret_scan_contract(narrowed_source)


def test_helpers_skip_heredoc_bodies_and_strip_git_repo_env() -> None:
    heredoc_script = (
        "cat > out <<'EOF'\n"
        "$RUNNER_TEMP/gitleaks.ignore\n"
        "rm -rf /\n"
        "EOF\n"
        "cat <<-END\n"
        "\t# inside tab-indented heredoc\n"
        "\techo fake\n"
        "\tEND\n"
        'cat <<< "here-string"\n'
        'echo "not <<EOF a heredoc"\n'
        "mask=$((1 << 4))\n"
        "echo after_shift\n"
    )
    cmds = active_shell_commands(heredoc_script)
    assert cmds == [
        ["cat", ">", "out", "<<", "EOF"],
        ["cat", "<<", "-END"],
        ["cat", "<<<", "here-string"],
        ["echo", "not <<EOF a heredoc"],
        ["mask=$", "((", "1", "<<", "4", "))"],
        ["echo", "after_shift"],
    ]

    dirty = {
        "PATH": "/usr/bin",
        "GIT_DIR": "/nonexistent/.git",
        "GIT_WORK_TREE": "/nonexistent",
        "GIT_INDEX_FILE": "/nonexistent/index",
        "GIT_COMMON_DIR": "/nonexistent/common",
        "GIT_OBJECT_DIRECTORY": "/nonexistent/objects",
        "GIT_ALTERNATE_OBJECT_DIRECTORIES": "/nonexistent/alt",
        "GIT_PREFIX": "subdir/",
    }
    clean = isolated_git_env(dirty)
    for var in (
        "GIT_DIR",
        "GIT_WORK_TREE",
        "GIT_INDEX_FILE",
        "GIT_COMMON_DIR",
        "GIT_OBJECT_DIRECTORY",
        "GIT_ALTERNATE_OBJECT_DIRECTORIES",
        "GIT_PREFIX",
    ):
        assert var not in clean, f"{var} leaked through isolated_git_env"
