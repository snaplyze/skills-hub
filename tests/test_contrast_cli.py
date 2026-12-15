from __future__ import annotations

import io
import json
import subprocess
import sys
from contextlib import redirect_stderr, redirect_stdout
from pathlib import Path
from types import SimpleNamespace

import pytest

from scripts import validate

REPO_ROOT = Path(__file__).resolve().parents[1]
CONTRAST = REPO_ROOT / "skills" / "frontend-design" / "scripts" / "contrast.py"
_CONTRAST_MODULE = validate.load_contrast_module(CONTRAST)


def run_contrast_cli(*args: str, input_text: str | None = None) -> subprocess.CompletedProcess[str]:
    return subprocess.run(
        [sys.executable, str(CONTRAST), *args],
        capture_output=True,
        text=True,
        input=input_text,
        timeout=30,
        check=False,
    )


def run_contrast(*args: str, input_text: str | None = None) -> SimpleNamespace:
    out, err = io.StringIO(), io.StringIO()
    old_stdin = sys.stdin
    try:
        if input_text is not None:
            sys.stdin = io.StringIO(input_text)
        with redirect_stdout(out), redirect_stderr(err):
            try:
                rc = _CONTRAST_MODULE.main(list(args))
            except SystemExit as exc:
                rc = exc.code if isinstance(exc.code, int) else 2
    finally:
        sys.stdin = old_stdin
    return SimpleNamespace(returncode=rc, stdout=out.getvalue(), stderr=err.getvalue())


@pytest.mark.parametrize(
    ("fg", "bg", "expected"),
    [
        ("#000000", "#ffffff", "21.00"),
        ("#000", "#fff", "21.00"),
        ("rgb(0 0 0)", "white", "21.00"),
        ("rgb(0, 0, 0)", "white", "21.00"),
        ("rgb(10% 10% 10%)", "white", "17.49"),
        ("hsl(0 0% 0%)", "white", "21.00"),
        ("black", "white", "21.00"),
        ("#00000080", "#ffffff", "4.00"),
        ("rgba(0, 0, 0, 0.8)", "white", "12.63"),
        ("hsla(0 0% 0% / 0.8)", "white", "12.63"),
    ],
)
def test_color_formats(fg: str, bg: str, expected: str) -> None:
    result = run_contrast(fg, bg)
    assert result.returncode == 0, result.stderr
    assert f"contrast: {expected}:1" in result.stdout


def test_json_output() -> None:
    result = run_contrast("#000000", "#ffffff", "--json", "--size", "ui")
    assert result.returncode == 0, result.stderr
    payload = json.loads(result.stdout)
    assert len(payload) == 1
    entry = payload[0]
    assert entry["fg"] == "#000000"
    assert entry["bg"] == "#ffffff"
    assert entry["size"] == "ui"
    assert entry["ratio"] == 21.0
    assert entry["aa"] is True
    assert entry["aaa"] is None
    assert entry["aa_threshold"] == 3.0


def test_quiet_output_and_exit_code() -> None:
    failing = run_contrast("#777777", "#ffffff", "--check", "--quiet")
    assert failing.returncode == 1
    assert "0 pass, 1 fail (AA)" in failing.stdout
    # Ratios truncate toward zero (WCAG 1.4.3 never rounds up): 4.478089 -> 4.47.
    assert "contrast: 4.47:1" in failing.stdout

    passing = run_contrast("#000000", "#ffffff", "--quiet")
    assert passing.returncode == 0
    assert "1 pass, 0 fail (AA)" in passing.stdout
    assert "contrast:" not in passing.stdout


def test_pairs_from_stdin() -> None:
    payload = json.dumps(
        {
            "pairs": [
                {
                    "label": "stdin pass",
                    "fg": "#000000",
                    "bg": "#ffffff",
                    "size": "normal",
                }
            ]
        }
    )
    result = run_contrast("--pairs", "-", "--check", input_text=payload)
    assert result.returncode == 0, result.stderr
    assert "stdin pass" in result.stdout

    failing_payload = json.dumps(
        [{"label": "stdin fail", "fg": "#777777", "bg": "#ffffff", "size": "normal"}]
    )
    failing = run_contrast("--pairs", "-", "--check", input_text=failing_payload)
    assert failing.returncode == 1
    assert "stdin fail" in failing.stdout


def test_check_controls_exit_code() -> None:
    without_check = run_contrast("#777777", "#ffffff")
    assert without_check.returncode == 0
    assert "FAIL" in without_check.stdout

    with_check = run_contrast("#777777", "#ffffff", "--check")
    assert with_check.returncode == 1


def test_missing_file_exits_two() -> None:
    result = run_contrast("--pairs", "/nonexistent/contrast-pairs.json")
    assert result.returncode == 2
    assert "error:" in result.stderr


def test_invalid_colors_exit_two() -> None:
    direct = run_contrast("not-a-color", "#ffffff")
    assert direct.returncode == 2
    assert "error:" in direct.stderr

    payload = json.dumps([{"label": "bad", "fg": "#zzzzzz", "bg": "#ffffff"}])
    pairs = run_contrast("--pairs", "-", input_text=payload)
    assert pairs.returncode == 2
    assert "error:" in pairs.stderr


def test_invalid_pairs_shape_exits_two() -> None:
    payload = json.dumps([{"label": "missing bg", "fg": "#000000"}])
    result = run_contrast("--pairs", "-", input_text=payload)
    assert result.returncode == 2
    assert "needs 'fg' and 'bg'" in result.stderr


def test_self_test() -> None:
    result = run_contrast("--self-test")
    assert result.returncode == 0, result.stderr
    assert not any(line.startswith("FAIL:") for line in result.stdout.splitlines())
    assert result.stdout.count("ok:") >= 7


def test_cli_subprocess_smoke() -> None:
    ok = run_contrast_cli("#000000", "#ffffff", "--check")
    assert ok.returncode == 0, ok.stderr
    assert "contrast: 21.00:1" in ok.stdout

    stdin_fail = run_contrast_cli(
        "--pairs",
        "-",
        "--check",
        input_text=json.dumps([{"label": "cli fail", "fg": "#777777", "bg": "#ffffff"}]),
    )
    assert stdin_fail.returncode == 1
    assert "cli fail" in stdin_fail.stdout

    bad = run_contrast_cli("not-a-color", "#ffffff")
    assert bad.returncode == 2
    assert "error:" in bad.stderr


@pytest.mark.parametrize(
    "bad_color",
    [
        "####000000",
        "#+f+f+f",
        "#-1-1-1",
        "rgb(0, 0, 0, 1, 999)",
        "rgb(0, 0, 0 / 0.5)",
        "rgb(0 0 0 0.5)",
        "hsl(0 0% 0% 0.5)",
        "rgb(255, 50%, 0)",
        "rgb(1_00 0 0)",
        "rgb(100 % 0% 0%)",
        "rgb(100 %, 0%, 0%)",
        "rgb(12. 0 0)",
        "rgb(0 0 0 / 50 %)",
        "rgb(\u0662\u0665\u0665 0 0)",
        "rgb(nan 0 0)",
        "rgb(inf 0 0)",
        "hsl(1deg20 50% 50%)",
        "hsl(12.deg 50% 50%)",
        "hsl(0 50 % 50%)",
        "hsl(0, 50 %, 50%)",
        "hsl(0 50% 50% / 0.5 / 0.5)",
    ],
)
def test_malformed_hex_rgb_hsl_and_non_finite_colors_exit_two(bad_color: str) -> None:
    result = run_contrast(bad_color, "#ffffff")
    assert result.returncode == 2
    assert "error:" in result.stderr


@pytest.mark.parametrize(
    ("fg", "bg", "expected"),
    [
        # Displayed ratios truncate toward zero so sub-threshold pairs never round up.
        ("#0008", "#ffffff", "4.47"),
        ("hsl(0 0 0)", "#ffffff", "21.00"),
        ("hsl(0.5turn 100 50)", "#000000", "16.74"),
        ("hsl(200grad 100% 50%)", "#000000", "16.74"),
        ("hsl(3.14159265rad 100% 50%)", "#000000", "16.74"),
        ("rgb(10%, 10%, 10%)", "white", "17.49"),
        ("rgb(+0e0 0 0 / .5)", "white", "3.97"),
        ("rgb(0 0 0 / 80%)", "white", "12.63"),
        ("hsl(0 0% 0% / 50%)", "white", "3.97"),
        ("#000000", "rgba(0, 0, 0, 0.5)", "5.28"),
        ("rgba(255, 255, 255, 0.9)", "rgba(0, 0, 0, 0.8)", "10.55"),
    ],
)
def test_css_color4_hsl_angles_unitless_and_rgba_hex(fg: str, bg: str, expected: str) -> None:
    result = run_contrast(fg, bg, "--label", "color4 probe", "--size", "large")
    assert result.returncode == 0, result.stderr
    assert "color4 probe" in result.stdout
    assert f"contrast: {expected}:1" in result.stdout


def test_color_hex_rounding_and_flatten_clamping() -> None:
    color_cls = _CONTRAST_MODULE.Color
    assert color_cls(0.0, 0.0, 0.0, 0.999).hex() == "#000000"
    assert color_cls(0.0, 0.0, 0.0, 0.5).hex() == "#00000080"

    # Directly constructed out-of-range Color instances must clamp safely in flatten().
    clamped_opaque = _CONTRAST_MODULE.flatten(color_cls(300.0, -50.0, 128.0, 1.5))
    assert clamped_opaque == color_cls(255.0, 0.0, 128.0, 1.0)

    clamped_blend = _CONTRAST_MODULE.flatten(
        color_cls(300.0, -20.0, 0.0, 0.5),
        color_cls(-10.0, 400.0, 0.0, 1.0),
    )
    assert clamped_blend == color_cls(127.5, 127.5, 0.0, 1.0)

    clamped_neg_alpha = _CONTRAST_MODULE.flatten(
        color_cls(100.0, 100.0, 100.0, -0.5),
        color_cls(0.0, 255.0, 0.0, 1.0),
    )
    assert clamped_neg_alpha == color_cls(0.0, 255.0, 0.0, 1.0)


@pytest.mark.parametrize(
    "overflow_hue",
    [
        "hsl(1e307turn 100% 50%)",
        "hsl(1e307rad 100% 50%)",
    ],
)
def test_aud56_overflowing_finite_hue_exits_two(overflow_hue: str) -> None:
    result = run_contrast(overflow_hue, "#ffffff")
    assert result.returncode == 2
    assert "error:" in result.stderr


@pytest.mark.parametrize("empty_payload", ["[]", '{"pairs": []}'])
def test_aud56_empty_pairs_fail_closed(empty_payload: str) -> None:
    result = run_contrast("--pairs", "-", "--check", input_text=empty_payload)
    assert result.returncode == 2
    assert "error:" in result.stderr


def test_aud56_ratio_truncates_toward_zero_and_never_prints_450_fail() -> None:
    text_res = run_contrast("#767776", "#ffffff", "--check")
    assert text_res.returncode == 1
    assert "contrast: 4.49:1" in text_res.stdout
    assert "contrast: 4.50:1" not in text_res.stdout
    assert "AA (4.5:1): FAIL" in text_res.stdout

    json_res = run_contrast("#767776", "#ffffff", "--json", "--check")
    assert json_res.returncode == 1
    entry = json.loads(json_res.stdout)[0]
    assert entry["ratio"] == 4.49
    assert entry["aa"] is False


def test_aud56_multiline_function_and_cli_flag_validation() -> None:
    multiline = run_contrast("rgb(\n  27\n  25\n  22\n)", "#f7f6f2", "--check")
    assert multiline.returncode == 0, multiline.stderr

    empty_pairs_flag = run_contrast("--pairs", "")
    assert empty_pairs_flag.returncode == 2
    assert "error:" in empty_pairs_flag.stderr

    for conflicting in (
        ("--pairs", "-", "#000000", "#ffffff"),
        ("--pairs", "-", "--size", "large"),
        ("--pairs", "-", "--label", "extra"),
        ("--tokens", "tokens.css", "#000000", "#ffffff"),
    ):
        res = run_contrast(*conflicting)
        assert res.returncode == 2, conflicting


def test_aud56_combinations_with_tokens_and_warning_without_tokens(tmp_path: Path) -> None:
    assets = REPO_ROOT / "skills" / "frontend-design" / "assets"
    pairs_path = assets / "token-contrast-pairs.json"
    tokens_path = assets / "tokens.css"

    # Full standalone validation: 64 literal pairs + 35 semantic combinations = 99 checks.
    full = run_contrast(
        "--pairs", str(pairs_path), "--tokens", str(tokens_path), "--check", "--quiet"
    )
    assert full.returncode == 0, full.stderr + full.stdout
    assert "Summary: 99 pass, 0 fail (AA)" in full.stdout
    assert "warning:" not in full.stderr.lower()

    # Without --tokens, combinations must not be skipped silently.
    without_tokens = run_contrast("--pairs", str(pairs_path), "--check", "--quiet")
    assert without_tokens.returncode == 0
    assert "Summary: 64 pass, 0 fail (AA)" in without_tokens.stdout
    assert "warning:" in without_tokens.stderr.lower()
    assert "35" in without_tokens.stderr

    # A failing semantic combination must fail --check with exit code 1.
    bad_css = tmp_path / "bad-tokens.css"
    bad_css.write_text(
        ":root { --color-text: #888888; --color-surface: #999999; }\n",
        encoding="utf-8",
    )
    bad_pairs = tmp_path / "bad-pairs.json"
    bad_pairs.write_text(
        json.dumps(
            {
                "pairs": [],
                "combinations": [
                    {
                        "label": "light: text / surface",
                        "theme": "light",
                        "fg": "--color-text",
                        "bg": "--color-surface",
                        "size": "normal",
                    }
                ],
            }
        ),
        encoding="utf-8",
    )
    failing_combo = run_contrast("--pairs", str(bad_pairs), "--tokens", str(bad_css), "--check")
    assert failing_combo.returncode == 1
    assert "light: text / surface" in failing_combo.stdout

    # Unknown token inside combinations must fail closed with exit code 2.
    broken_pairs = tmp_path / "broken-pairs.json"
    broken_pairs.write_text(
        json.dumps(
            {
                "pairs": [],
                "combinations": [
                    {
                        "label": "light: missing / surface",
                        "theme": "light",
                        "fg": "--color-does-not-exist",
                        "bg": "--color-surface",
                        "size": "normal",
                    }
                ],
            }
        ),
        encoding="utf-8",
    )
    unresolved = run_contrast("--pairs", str(broken_pairs), "--tokens", str(bad_css), "--check")
    assert unresolved.returncode == 2
    assert "error:" in unresolved.stderr


def test_aud56_css_token_parser_scoping_cycles_and_malformed_inputs(tmp_path: Path) -> None:
    def combo_file(name: str, combos: list[object], pairs: list[object] | None = None) -> Path:
        p = tmp_path / name
        p.write_text(json.dumps({"pairs": pairs or [], "combinations": combos}), encoding="utf-8")
        return p

    light_combo = [
        {
            "label": "light: fg / bg",
            "theme": "light",
            "fg": "--color-fg",
            "bg": "--color-bg",
            "size": "normal",
        }
    ]
    dark_combo = [
        {
            "label": "dark: fg / bg",
            "theme": "dark",
            "fg": "--color-fg",
            "bg": "--color-bg",
            "size": "normal",
        }
    ]
    p_light = combo_file("light.json", light_combo)
    p_dark = combo_file("dark.json", dark_combo)

    # 1. @media overrides (top-level and nested) + nested selectors must NOT override default tokens.
    scoped_css = tmp_path / "scoped.css"
    scoped_css.write_text(
        "@layer tokens {\n"
        "  :root {\n"
        "    --color-fg: #888888;\n"
        "    --color-bg: #999999;\n"
        "    @media (prefers-contrast: more) { --color-fg: #000000; }\n"
        "    .inverted { --color-fg: #000000; }\n"
        "  }\n"
        "}\n"
        "@media (prefers-contrast: more) {\n"
        "  :root { --color-fg: #000000; }\n"
        "}\n",
        encoding="utf-8",
    )
    scoped_res = run_contrast("--pairs", str(p_light), "--tokens", str(scoped_css), "--check")
    assert scoped_res.returncode == 1, scoped_res.stdout + scoped_res.stderr

    # 2. Missing trailing semicolon, :root[data-theme="dark"], unquoted [data-theme=dark],
    #    var() fallback, and CSS comments containing fake declarations/braces.
    valid_css = tmp_path / "valid.css"
    valid_css.write_text(
        ":root { /* fake } --color-fg: #888888; */\n"
        "  --color-fg: var(--missing, #111111);\n"
        "  --color-bg: #ffffff\n"
        "}\n"
        ":root[data-theme='dark'] {\n"
        "  --color-fg: #ffffff;\n"
        "  --color-bg: #111111\n"
        "}\n",
        encoding="utf-8",
    )
    for pf, expected_colors in (
        (p_light, "fg #111111  bg #ffffff"),
        (p_dark, "fg #ffffff  bg #111111"),
    ):
        ok = run_contrast("--pairs", str(pf), "--tokens", str(valid_css), "--check")
        assert ok.returncode == 0, ok.stdout + ok.stderr
        assert expected_colors in ok.stdout

    unquoted_dark_css = tmp_path / "unquoted-dark.css"
    unquoted_dark_css.write_text(
        ":root { --color-fg: #888888; --color-bg: #999999 }\n"
        "[data-theme=dark] { --color-fg: #ffffff; --color-bg: #000000 }\n",
        encoding="utf-8",
    )
    ok_unquoted = run_contrast(
        "--pairs", str(p_dark), "--tokens", str(unquoted_dark_css), "--check"
    )
    assert ok_unquoted.returncode == 0, ok_unquoted.stdout + ok_unquoted.stderr

    # 3. Cyclic var() MUST fail closed even when a fallback is supplied (both declaration orders).
    for idx, decls in enumerate(
        (
            "--color-fg: var(--color-fg, #000000); --color-bg: #ffffff;",
            "--color-fg: var(--b); --b: var(--color-fg, #000000); --color-bg: #ffffff;",
            "--b: var(--color-fg, #000000); --color-fg: var(--b); --color-bg: #ffffff;",
        )
    ):
        cyc_css = tmp_path / f"cycle-{idx}.css"
        cyc_css.write_text(f":root {{ {decls} }}\n", encoding="utf-8")
        cyc_res = run_contrast("--pairs", str(p_light), "--tokens", str(cyc_css), "--check")
        assert cyc_res.returncode == 2, f"cycle case {idx} should fail closed: {cyc_res.stdout}"
        assert "error:" in cyc_res.stderr

    # 4. Unclosed '{', unclosed '/*' comment, and unclosed quote must fail closed (rc=2).
    for idx, broken in enumerate(
        (
            ":root { --color-fg: #000000; --color-bg: #ffffff;",
            ":root { /* unclosed comment --color-fg: #000000; --color-bg: #ffffff; }",
            ':root { --note: "unclosed; --color-fg: #000000; --color-bg: #ffffff; }',
            ":root { --color-fg: #000000; --color-bg: #ffffff; } }",
        )
    ):
        malformed_css = tmp_path / f"malformed-{idx}.css"
        malformed_css.write_text(broken, encoding="utf-8")
        res = run_contrast("--pairs", str(p_light), "--tokens", str(malformed_css), "--check")
        assert res.returncode == 2, f"malformed CSS {idx} should fail closed"
        assert "error:" in res.stderr

    # 5. Bad/empty --tokens must fail closed even when pairs JSON has NO combinations.
    literal_only = tmp_path / "literal-only.json"
    literal_only.write_text(
        json.dumps({"pairs": [{"fg": "#000000", "bg": "#ffffff", "size": "normal"}]}),
        encoding="utf-8",
    )
    missing_tokens = run_contrast(
        "--pairs", str(literal_only), "--tokens", str(tmp_path / "nope.css"), "--check"
    )
    assert missing_tokens.returncode == 2
    assert "error:" in missing_tokens.stderr

    empty_tokens_flag = run_contrast("--pairs", str(literal_only), "--tokens", "")
    assert empty_tokens_flag.returncode == 2
    assert "error:" in empty_tokens_flag.stderr

    # 6. Malformed combinations payloads must fail closed (rc=2).
    for idx, payload in enumerate(
        (
            {"pairs": [], "combinations": "not-a-list"},
            {"pairs": [], "combinations": ["not-an-object"]},
            {"pairs": [], "combinations": [{"label": "x", "theme": "light", "fg": "--color-fg"}]},
            {
                "pairs": [],
                "combinations": [
                    {
                        "label": "sepia: fg / bg",
                        "theme": "sepia",
                        "fg": "--color-fg",
                        "bg": "--color-bg",
                        "size": "normal",
                    }
                ],
            },
        )
    ):
        bad_payload = tmp_path / f"bad-combos-{idx}.json"
        bad_payload.write_text(json.dumps(payload), encoding="utf-8")
        res = run_contrast("--pairs", str(bad_payload), "--tokens", str(valid_css), "--check")
        assert res.returncode == 2, f"bad combos {idx} should fail closed"
        assert "error:" in res.stderr


def test_aud61_file_pairs_transparent_malformed_json_and_json_aaa(tmp_path: Path) -> None:
    # 1. File-based --pairs <file> (not stdin '-').
    pairs_file = tmp_path / "pairs.json"
    pairs_file.write_text(
        json.dumps([{"label": "ink on paper", "fg": "#1b1916", "bg": "#f7f6f2", "size": "normal"}]),
        encoding="utf-8",
    )
    ok = run_contrast("--pairs", str(pairs_file), "--check")
    assert ok.returncode == 0, ok.stdout + ok.stderr
    assert "ink on paper" in ok.stdout

    # 2. transparent keyword composites onto opaque background -> 1.00:1 FAIL.
    trans = run_contrast("transparent", "#ffffff", "--json", "--check")
    assert trans.returncode == 1
    trans_entry = json.loads(trans.stdout)[0]
    assert trans_entry["ratio"] == 1.0
    assert trans_entry["aa"] is False

    # 3. Malformed JSON and unknown size fail closed with exit code 2.
    bad_json = tmp_path / "bad.json"
    bad_json.write_text("{not-json", encoding="utf-8")
    assert run_contrast("--pairs", str(bad_json)).returncode == 2

    bad_size_file = tmp_path / "bad-size.json"
    bad_size_file.write_text(
        json.dumps([{"fg": "#000000", "bg": "#ffffff", "size": "bogus"}]),
        encoding="utf-8",
    )
    assert run_contrast("--pairs", str(bad_size_file)).returncode == 2
    assert run_contrast("#000000", "#ffffff", "--size", "bogus").returncode == 2

    # 4. --json with --size normal emits boolean aaa (True for 21:1, False for 4.54:1)
    #    and None for --size ui.
    hi = json.loads(run_contrast("#000000", "#ffffff", "--size", "normal", "--json").stdout)[0]
    assert hi["aa"] is True and hi["aaa"] is True

    mid = json.loads(run_contrast("#767676", "#ffffff", "--size", "normal", "--json").stdout)[0]
    assert mid["aa"] is True and mid["aaa"] is False

    ui = json.loads(run_contrast("#000000", "#ffffff", "--size", "ui", "--json").stdout)[0]
    assert ui["aa"] is True and ui["aaa"] is None


def test_aud67_oklab_oklch_parsing_and_conversion(tmp_path: Path) -> None:
    import math

    # 1. Exact anchors: black, white, pure sRGB red, green, and blue (including negative axes).
    assert _CONTRAST_MODULE.parse_color("oklab(0 0 0)").hex() == "#000000"
    assert _CONTRAST_MODULE.parse_color("oklab(1 0 0)").hex() == "#ffffff"
    assert _CONTRAST_MODULE.parse_color("oklab(100% 0% 0%)").hex() == "#ffffff"
    assert _CONTRAST_MODULE.parse_color("oklch(0% 0 0)").hex() == "#000000"
    assert _CONTRAST_MODULE.parse_color("oklch(1 0 180deg)").hex() == "#ffffff"
    assert _CONTRAST_MODULE.parse_color("oklab(0.627955 0.224863 0.125846)").hex() == "#ff0000"
    assert _CONTRAST_MODULE.parse_color("oklab(0.86644 -0.233887 0.179498)").hex() == "#00ff00"
    assert _CONTRAST_MODULE.parse_color("oklab(0.452014 -0.032457 -0.311528)").hex() == "#0000ff"
    assert _CONTRAST_MODULE.parse_color("oklch(0.627955 0.257683 29.233885deg)").hex() == "#ff0000"
    # CSS Color 4 % scaling: oklab a/b 100% == 0.4 (signed), oklch C 100% == 0.4.
    assert (
        _CONTRAST_MODULE.parse_color("oklab(62.7955% 56.21575% 31.4615%)").hex()
        == _CONTRAST_MODULE.parse_color("oklab(0.627955 0.224863 0.125846)").hex()
    )
    assert (
        _CONTRAST_MODULE.parse_color("oklab(45.2014% -8.11425% -77.882%)").hex()
        == _CONTRAST_MODULE.parse_color("oklab(0.452014 -0.032457 -0.311528)").hex()
    )
    assert (
        _CONTRAST_MODULE.parse_color("oklch(62.7955% 64.42075% 29.233885)").hex()
        == _CONTRAST_MODULE.parse_color("oklch(0.627955 0.257683 29.233885deg)").hex()
    )
    # Alternate hue units: deg / turn / grad / rad.
    c_deg = _CONTRAST_MODULE.parse_color("oklch(0.62 0.16 180deg)")
    c_turn = _CONTRAST_MODULE.parse_color("oklch(0.62 0.16 0.5turn)")
    c_grad = _CONTRAST_MODULE.parse_color("oklch(0.62 0.16 200grad)")
    c_rad = _CONTRAST_MODULE.parse_color(f"oklch(0.62 0.16 {math.pi:.12f}rad)")
    assert c_deg.hex() == c_turn.hex() == c_grad.hex() == c_rad.hex()

    # Negative chroma in oklch() clamps to 0 (CSS Color 4 §9.3) -> neutral gray.
    neg_c = _CONTRAST_MODULE.parse_color("oklch(0.5 -0.2 120)")
    zero_c = _CONTRAST_MODULE.parse_color("oklch(0.5 0 120)")
    assert neg_c.hex() == zero_c.hex()

    # Alpha channel & finite gamut-safe clamping.
    alpha_c = _CONTRAST_MODULE.parse_color("oklch(0 0 0 / 50%)")
    assert alpha_c.hex() == "#00000080"
    gamut_c = _CONTRAST_MODULE.parse_color("oklch(0.7 0.4 150)")
    assert 0.0 <= gamut_c.r <= 255.0 and 0.0 <= gamut_c.g <= 255.0 and 0.0 <= gamut_c.b <= 255.0

    # Real examples from design-system.md & implementation.md work directly via CLI.
    cli_ok = run_contrast("oklch(0.22 0.02 80)", "oklch(0.97 0.01 80)", "--check", "--json")
    assert cli_ok.returncode == 0, cli_ok.stderr
    entry = json.loads(cli_ok.stdout)[0]
    assert entry["aa"] is True and entry["ratio"] > 12.0

    # End-to-end --tokens CSS resolution with oklch(... / alpha) and oklab(...) values.
    css_file = tmp_path / "oklch-tokens.css"
    css_file.write_text(
        ":root {\n"
        "  --color-ink: oklch(0.22 0.02 80);\n"
        "  --color-paper: oklab(0.97 0 0);\n"
        "}\n"
        '[data-theme="dark"] {\n'
        "  --color-ink: oklab(1 0 0);\n"
        "  --color-canvas: oklch(0.18 0.01 80);\n"
        "  --color-overlay: oklch(0 0 0 / 50%);\n"
        "}\n",
        encoding="utf-8",
    )
    combos_file = tmp_path / "oklch-combos.json"
    combos_file.write_text(
        json.dumps(
            {
                "pairs": [],
                "combinations": [
                    {
                        "label": "light: ink / paper",
                        "theme": "light",
                        "fg": "--color-ink",
                        "bg": "--color-paper",
                        "size": "normal",
                    },
                    {
                        "label": "dark: ink / overlay over canvas",
                        "theme": "dark",
                        "fg": "--color-ink",
                        "bg": "--color-overlay",
                        "backdrop": "--color-canvas",
                        "size": "normal",
                    },
                ],
            }
        ),
        encoding="utf-8",
    )
    combo_res = run_contrast("--pairs", str(combos_file), "--tokens", str(css_file), "--check")
    assert combo_res.returncode == 0, combo_res.stdout + combo_res.stderr
    assert "2 pass, 0 fail (AA)" in combo_res.stdout

    # Reject legacy comma syntax, wrong arity, invalid units, non-finite inputs, and float overflow.
    for bad in (
        "oklch(0.62, 0.16, 250)",
        "oklab(0.62, 0.1, -0.1)",
        "oklch(0.62 0.16)",
        "oklch(0.62 0.16 250 0.5)",
        "oklab(0.5 0.1 0.1 0.5)",
        "oklch(0.62 0.16 250px)",
        "oklab(0.5 0.1px 0.1)",
        "oklch(NaN 0.1 250)",
        "oklch(0.5 0.1 250 / )",
        "oklab(0.5 1e110 0)",
        "oklch(0.5 1e110 0)",
    ):
        with pytest.raises(ValueError):
            _CONTRAST_MODULE.parse_color(bad)


def test_aud67_backdrop_flag_and_pairs_support(tmp_path: Path) -> None:
    # White text on translucent dark bg:
    # - Over default WHITE backdrop: bg composites to mid-gray (~#808080) -> white text FAILS AA (3.97:1).
    # - Over dark canvas backdrop (#12110f): bg stays near-black -> white text PASSES AA (19.96:1)!
    default_white = run_contrast("#ffffff", "rgba(0, 0, 0, 0.5)", "--json", "--check")
    assert default_white.returncode == 1
    assert json.loads(default_white.stdout)[0]["aa"] is False

    dark_bg = run_contrast(
        "#ffffff", "rgba(0, 0, 0, 0.5)", "--backdrop", "#12110f", "--json", "--check"
    )
    assert dark_bg.returncode == 0, dark_bg.stderr
    dark_entry = json.loads(dark_bg.stdout)[0]
    assert dark_entry["aa"] is True and dark_entry["ratio"] > 18.0

    # --pairs with CLI --backdrop and per-pair JSON backdrop override.
    pairs_file = tmp_path / "backdrop-pairs.json"
    pairs_file.write_text(
        json.dumps(
            {
                "pairs": [
                    {
                        "label": "inherits cli dark backdrop",
                        "fg": "#ffffff",
                        "bg": "rgb(0 0 0 / 50%)",
                        "size": "normal",
                    },
                    {
                        "label": "explicit light backdrop override",
                        "fg": "#000000",
                        "bg": "rgb(255 255 255 / 50%)",
                        "backdrop": "#ffffff",
                        "size": "normal",
                    },
                ]
            }
        ),
        encoding="utf-8",
    )
    pair_res = run_contrast("--pairs", str(pairs_file), "--backdrop", "#12110f", "--check")
    assert pair_res.returncode == 0, pair_res.stdout + pair_res.stderr
    assert "2 pass, 0 fail (AA)" in pair_res.stdout

    # Combinations with literal backdrop and fail-closed errors on bad combination/pair backdrop.
    css_file = tmp_path / "bd-tokens.css"
    css_file.write_text(
        ":root { --color-ink: #ffffff; --color-overlay: rgb(0 0 0 / 50%); --color-canvas: #12110f; }\n",
        encoding="utf-8",
    )
    lit_combo = tmp_path / "lit-combo.json"
    lit_combo.write_text(
        json.dumps(
            {
                "pairs": [],
                "combinations": [
                    {
                        "label": "literal dark backdrop",
                        "theme": "light",
                        "fg": "--color-ink",
                        "bg": "--color-overlay",
                        "backdrop": "#12110f",
                        "size": "normal",
                    }
                ],
            }
        ),
        encoding="utf-8",
    )
    lit_res = run_contrast("--pairs", str(lit_combo), "--tokens", str(css_file), "--check")
    assert lit_res.returncode == 0, lit_res.stdout + lit_res.stderr

    for idx, bad_bd in enumerate(("--missing", "", 123, "--color-overlay")):
        bad_combo = tmp_path / f"bad-combo-bd-{idx}.json"
        bad_combo.write_text(
            json.dumps(
                {
                    "pairs": [],
                    "combinations": [
                        {
                            "label": f"bad bd {idx}",
                            "theme": "light",
                            "fg": "--color-ink",
                            "bg": "--color-overlay",
                            "backdrop": bad_bd,
                            "size": "normal",
                        }
                    ],
                }
            ),
            encoding="utf-8",
        )
        res = run_contrast("--pairs", str(bad_combo), "--tokens", str(css_file), "--check")
        assert res.returncode == 2, (bad_bd, res.stdout, res.stderr)
        assert "error:" in res.stderr

    for idx, bad_pair_bd in enumerate(("rgba(0, 0, 0, 0.5)", "", 123)):
        bad_pair = tmp_path / f"bad-pair-bd-{idx}.json"
        bad_pair.write_text(
            json.dumps(
                [
                    {
                        "fg": "#ffffff",
                        "bg": "rgb(0 0 0 / 50%)",
                        "backdrop": bad_pair_bd,
                        "size": "normal",
                    }
                ]
            ),
            encoding="utf-8",
        )
        res = run_contrast("--pairs", str(bad_pair), "--check")
        assert res.returncode == 2, (bad_pair_bd, res.stdout, res.stderr)
        assert "error:" in res.stderr

    # Translucent, empty, invalid, or --self-test-combined --backdrop fails closed with exit code 2.
    for bad_args in (
        ("#ffffff", "#000000", "--backdrop", "rgba(0, 0, 0, 0.5)"),
        ("#ffffff", "#000000", "--backdrop", "transparent"),
        ("#ffffff", "#000000", "--backdrop", ""),
        ("#ffffff", "#000000", "--backdrop", "not-a-color"),
        ("--self-test", "--backdrop", "#12110f"),
    ):
        res = run_contrast(*bad_args)
        assert res.returncode == 2, (bad_args, res.stdout, res.stderr)

    # Built-in --self-test stays green (including oklch/oklab & backdrop).
    st = run_contrast("--self-test")
    assert st.returncode == 0, st.stdout + st.stderr
