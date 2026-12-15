#!/usr/bin/env python3
"""
WCAG 2.2 contrast checker.

Usage:
    python3 contrast.py "#1b1916" "#f7f6f2"
    python3 contrast.py "#1b1916" "#f7f6f2" --label "body on canvas"
    python3 contrast.py "#2f8f7f" "#f7f6f2" --size ui
    python3 contrast.py "#ffffff" "rgb(0 0 0 / 50%)" --backdrop "#12110f"
    python3 contrast.py "oklch(0.22 0.02 80)" "oklch(0.97 0.01 80)" --check
    python3 contrast.py --pairs palette.json
    python3 contrast.py --pairs palette.json --tokens tokens.css --check
    python3 contrast.py --self-test

Supported color formats:
    #rgb, #rgba, #rrggbb, #rrggbbaa
    rgb(27 25 22), rgb(27, 25, 22), rgb(10% 9% 8%)
    rgba(27, 25, 22, 0.8), rgb(27 25 22 / 80%)
    hsl(30 20% 20%), hsl(30, 20%, 20%), hsla(30 20% 20% / 0.8)
    oklab(0.62 0.1 -0.1), oklab(62% 25% -25% / 0.8)
    oklch(0.62 0.16 250), oklch(62% 40% 250deg / 80%)
    transparent, white, black, red, green, blue

Alpha is composited over the background. If the background itself is
translucent, it is first composited over --backdrop (default: white; must be
opaque). Document the real backdrop when auditing a layered surface.

Exit codes:
    0  all checked pairs pass (or no --check was requested)
    1  at least one pair fails under --check
    2  invalid input or file error

No external dependencies.
"""

from __future__ import annotations

import argparse
import colorsys
import json
import math
import re
import sys
from collections.abc import Iterable, Sequence
from dataclasses import dataclass

NAMED_COLORS = {
    "transparent": (0.0, 0.0, 0.0, 0.0),
    "white": (255.0, 255.0, 255.0, 1.0),
    "black": (0.0, 0.0, 0.0, 1.0),
    "red": (255.0, 0.0, 0.0, 1.0),
    "green": (0.0, 128.0, 0.0, 1.0),
    "blue": (0.0, 0.0, 255.0, 1.0),
}

HEX_RE = re.compile(r"^#([0-9a-fA-F]{3}|[0-9a-fA-F]{4}|[0-9a-fA-F]{6}|[0-9a-fA-F]{8})$")
FN_RE = re.compile(r"^([a-zA-Z]+)\((.*)\)$", re.DOTALL)
CSS_NUMBER_RE = re.compile(
    r"^[+-]?(?:\d+(?:\.\d+)?|\.\d+)(?:e[+-]?\d+)?$",
    re.IGNORECASE | re.ASCII,
)
HUE_RE = re.compile(
    r"^([+-]?(?:\d+(?:\.\d+)?|\.\d+)(?:e[+-]?\d+)?)(deg|rad|grad|turn)?$",
    re.IGNORECASE | re.ASCII,
)
CSS_VAR_CALL_RE = re.compile(r"var\(", re.IGNORECASE)
CSS_CUSTOM_PROP_RE = re.compile(r"^--[a-zA-Z0-9_-]+$")
RATIO_EPS = 1e-12
_CSS_CYCLE = object()


@dataclass(frozen=True)
class Color:
    r: float
    g: float
    b: float
    a: float = 1.0

    def clamped(self) -> Color:
        return Color(
            min(255.0, max(0.0, self.r)),
            min(255.0, max(0.0, self.g)),
            min(255.0, max(0.0, self.b)),
            min(1.0, max(0.0, self.a)),
        )

    def hex(self) -> str:
        c = self.clamped()
        alpha_byte = round(c.a * 255)
        if alpha_byte < 255:
            return f"#{round(c.r):02x}{round(c.g):02x}{round(c.b):02x}{alpha_byte:02x}"
        return f"#{round(c.r):02x}{round(c.g):02x}{round(c.b):02x}"


WHITE = Color(255.0, 255.0, 255.0, 1.0)


@dataclass(frozen=True)
class Result:
    label: str
    fg: Color
    bg: Color
    ratio: float
    size: str
    aa: bool
    aaa: bool
    threshold: float
    aaa_threshold: float = math.nan
    size_label: str = ""


def _parse_finite_float(raw: str) -> float:
    if not CSS_NUMBER_RE.fullmatch(raw):
        raise ValueError(f"Invalid CSS number: {raw!r}")
    val = float(raw)
    if not math.isfinite(val):
        raise ValueError(f"Non-finite numeric value: {raw!r}")
    return val


def parse_channel(value: str, scale: float = 255.0) -> float:
    value = value.strip()
    if value.endswith("%"):
        return _parse_finite_float(value[:-1]) / 100.0 * scale
    return _parse_finite_float(value)


def parse_hsl_percent(value: str) -> float:
    """Parse CSS Color 4 HSL saturation/lightness (percentage or unitless 0..100)."""
    value = value.strip()
    raw = _parse_finite_float(value[:-1]) if value.endswith("%") else _parse_finite_float(value)
    return min(1.0, max(0.0, raw / 100.0))


def parse_oklab_lightness(value: str) -> float:
    """Parse CSS Color 4 Oklab/Oklch L (0..1 number or 0%..100% percentage)."""
    value = value.strip()
    raw = (
        _parse_finite_float(value[:-1]) / 100.0
        if value.endswith("%")
        else _parse_finite_float(value)
    )
    return min(1.0, max(0.0, raw))


def parse_oklab_axis(value: str) -> float:
    """Parse CSS Color 4 Oklab a/b axis (number or percentage where 100% = 0.4)."""
    value = value.strip()
    if value.endswith("%"):
        return _parse_finite_float(value[:-1]) / 100.0 * 0.4
    return _parse_finite_float(value)


def parse_oklch_chroma(value: str) -> float:
    """Parse CSS Color 4 Oklch C chroma (>= 0; number or percentage where 100% = 0.4)."""
    value = value.strip()
    raw = (
        _parse_finite_float(value[:-1]) / 100.0 * 0.4
        if value.endswith("%")
        else _parse_finite_float(value)
    )
    return max(0.0, raw)


def _linear_to_srgb(channel: float) -> float:
    c = min(1.0, max(0.0, channel))
    if c <= 0.0031308:
        return 12.92 * c
    return 1.055 * (c ** (1.0 / 2.4)) - 0.055


def _oklab_to_color(lightness: float, a: float, b: float, alpha: float) -> Color:
    """Convert CSS Color 4 Oklab (L, a, b) to clamped sRGB Color."""
    l_ = lightness + 0.3963377774 * a + 0.2158037573 * b
    m_ = lightness - 0.1055613458 * a - 0.0638541728 * b
    s_ = lightness - 0.0894841775 * a - 1.2914855480 * b

    l_cubed = l_ * l_ * l_
    m_cubed = m_ * m_ * m_
    s_cubed = s_ * s_ * s_

    r_lin = +4.0767416621 * l_cubed - 3.3077115913 * m_cubed + 0.2309699292 * s_cubed
    g_lin = -1.2684380046 * l_cubed + 2.6097574011 * m_cubed - 0.3413193965 * s_cubed
    b_lin = -0.0041960863 * l_cubed - 0.7034186147 * m_cubed + 1.7076147010 * s_cubed

    if not (math.isfinite(r_lin) and math.isfinite(g_lin) and math.isfinite(b_lin)):
        raise ValueError(f"Oklab color ({lightness}, {a}, {b}) overflows finite sRGB range")

    return Color(
        _linear_to_srgb(r_lin) * 255.0,
        _linear_to_srgb(g_lin) * 255.0,
        _linear_to_srgb(b_lin) * 255.0,
        alpha,
    ).clamped()


def parse_hue(value: str) -> float:
    match = HUE_RE.fullmatch(value.strip().lower())
    if not match:
        raise ValueError(f"Invalid hue value: {value!r}")
    angle = _parse_finite_float(match.group(1))
    unit = match.group(2) or "deg"
    if unit == "rad":
        angle = math.degrees(angle)
    elif unit == "grad":
        angle *= 0.9
    elif unit == "turn":
        angle *= 360.0
    if not math.isfinite(angle):
        raise ValueError(f"Hue value overflows finite range: {value!r}")
    return angle % 360.0


def parse_hex(value: str) -> Color:
    match = HEX_RE.fullmatch(value.strip())
    if not match:
        raise ValueError(f"Invalid hex color: {value!r}")
    raw = match.group(1)
    if len(raw) in (3, 4):
        raw = "".join(ch * 2 for ch in raw)
    r = int(raw[0:2], 16)
    g = int(raw[2:4], 16)
    b = int(raw[4:6], 16)
    a = int(raw[6:8], 16) / 255.0 if len(raw) == 8 else 1.0
    return Color(float(r), float(g), float(b), a)


def parse_alpha(value: str | None) -> float:
    if value is None:
        return 1.0
    value = value.strip()
    if not value:
        raise ValueError("Empty alpha channel")
    if value.endswith("%"):
        return min(1.0, max(0.0, _parse_finite_float(value[:-1]) / 100.0))
    return min(1.0, max(0.0, _parse_finite_float(value)))


def parse_function(value: str) -> Color:
    match = FN_RE.match(value.strip())
    if not match:
        raise ValueError(f"Invalid color function: {value!r}")
    name = match.group(1).lower()
    body = match.group(2).strip()

    has_slash = "/" in body
    if has_slash:
        if body.count("/") > 1:
            raise ValueError(f"Invalid color function: {value!r}")
        main, alpha_part = body.split("/", 1)
        if "," in main:
            raise ValueError(f"Mixed comma and slash syntax in color function: {value!r}")
        alpha = parse_alpha(alpha_part)
    else:
        main = body
        alpha = 1.0

    # Support both comma-separated (legacy) and space-separated (CSS Color 4) syntax.
    is_comma = "," in main
    if is_comma:
        parts = [p.strip() for p in main.split(",")]
        if any(not p for p in parts):
            raise ValueError(f"Empty argument in color function: {value!r}")
    else:
        parts = main.split()

    if is_comma:
        if len(parts) not in (3, 4):
            raise ValueError(f"Invalid {name}() color: {value!r}")
    elif len(parts) != 3:
        raise ValueError(f"Invalid {name}() color: {value!r}")

    if name in ("rgb", "rgba"):
        if is_comma:
            is_pct = [p.endswith("%") for p in parts[:3]]
            if any(is_pct) and not all(is_pct):
                raise ValueError(
                    f"Mixed number and percentage channels in legacy {name}(): {value!r}"
                )
        r = parse_channel(parts[0])
        g = parse_channel(parts[1])
        b = parse_channel(parts[2])
        if len(parts) == 4:
            alpha = parse_alpha(parts[3])
        return Color(r, g, b, alpha).clamped()

    if name in ("hsl", "hsla"):
        hue = parse_hue(parts[0])
        sat = parse_hsl_percent(parts[1])
        light = parse_hsl_percent(parts[2])
        if len(parts) == 4:
            alpha = parse_alpha(parts[3])
        r, g, b = colorsys.hls_to_rgb(hue / 360.0, light, sat)
        return Color(r * 255.0, g * 255.0, b * 255.0, alpha).clamped()

    if name == "oklab":
        if is_comma:
            raise ValueError(f"oklab() requires space-separated CSS Color 4 syntax: {value!r}")
        lightness = parse_oklab_lightness(parts[0])
        a_axis = parse_oklab_axis(parts[1])
        b_axis = parse_oklab_axis(parts[2])
        return _oklab_to_color(lightness, a_axis, b_axis, alpha)

    if name == "oklch":
        if is_comma:
            raise ValueError(f"oklch() requires space-separated CSS Color 4 syntax: {value!r}")
        lightness = parse_oklab_lightness(parts[0])
        chroma = parse_oklch_chroma(parts[1])
        hue_rad = math.radians(parse_hue(parts[2]))
        a_axis = chroma * math.cos(hue_rad)
        b_axis = chroma * math.sin(hue_rad)
        return _oklab_to_color(lightness, a_axis, b_axis, alpha)

    raise ValueError(f"Unsupported color function: {name!r}")


def parse_color(value: str) -> Color:
    value = value.strip()
    if not value:
        raise ValueError("Empty color")
    lower = value.lower()
    if lower in NAMED_COLORS:
        return Color(*NAMED_COLORS[lower])
    if lower.startswith("#"):
        return parse_hex(lower)
    if lower.startswith(("rgb(", "rgba(", "hsl(", "hsla(", "oklab(", "oklch(")):
        return parse_function(lower)
    raise ValueError(
        f"Unsupported color {value!r}; use hex, rgb(), hsl(), oklab(), oklch(), or a named color"
    )


def parse_opaque_backdrop(value: str) -> Color:
    """Parse an opaque backdrop color; fail closed on translucent colors."""
    color = parse_color(value).clamped()
    if color.a < 1.0:
        raise ValueError(f"Backdrop color must be opaque (alpha = 1.0): {value!r}")
    return color


def flatten(color: Color, backdrop: Color = WHITE) -> Color:
    """Composite a possibly translucent color over an opaque backdrop."""
    c = color.clamped()
    b = backdrop.clamped()
    if c.a >= 1.0:
        return Color(c.r, c.g, c.b, 1.0)
    a = c.a
    inv = 1.0 - a
    return Color(
        c.r * a + b.r * inv,
        c.g * a + b.g * inv,
        c.b * a + b.b * inv,
        1.0,
    )


def composite(fg: Color, bg: Color, backdrop: Color = WHITE) -> tuple[Color, Color]:
    """Return the effective foreground and background after alpha compositing."""
    effective_bg = flatten(bg, backdrop)
    effective_fg = flatten(fg, effective_bg)
    return effective_fg, effective_bg


def linear_channel(channel: float) -> float:
    c = channel / 255.0
    if c <= 0.04045:
        return c / 12.92
    return ((c + 0.055) / 1.055) ** 2.4


def _opaque_luminance(color: Color) -> float:
    return (
        0.2126 * linear_channel(color.r)
        + 0.7152 * linear_channel(color.g)
        + 0.0722 * linear_channel(color.b)
    )


def luminance(color: Color) -> float:
    return _opaque_luminance(flatten(color))


def contrast_ratio(fg: Color, bg: Color, backdrop: Color = WHITE) -> float:
    fg_eff, bg_eff = composite(fg, bg, backdrop=backdrop)
    l1 = _opaque_luminance(fg_eff)
    l2 = _opaque_luminance(bg_eff)
    lighter, darker = (l1, l2) if l1 >= l2 else (l2, l1)
    return (lighter + 0.05) / (darker + 0.05)


def thresholds(size: str) -> tuple[float, float, str]:
    """Return (AA threshold, AAA threshold, human label)."""
    normalized = size.strip().lower()
    if normalized in ("large", "large-text"):
        return 3.0, 4.5, "large text"
    if normalized in ("ui", "non-text", "nontext", "graphic"):
        return 3.0, math.nan, "UI / non-text"
    if normalized in ("normal", "body", "text"):
        return 4.5, 7.0, "normal text"
    raise ValueError(f"Unknown size {size!r}; use normal, large, or ui")


def check_pair(
    fg: Color, bg: Color, label: str, size: str = "normal", backdrop: Color = WHITE
) -> Result:
    aa_threshold, aaa_threshold, size_label = thresholds(size)
    ratio = contrast_ratio(fg, bg, backdrop=backdrop)
    aa = ratio + RATIO_EPS >= aa_threshold
    aaa = (ratio + RATIO_EPS >= aaa_threshold) if not math.isnan(aaa_threshold) else False
    return Result(label, fg, bg, ratio, size, aa, aaa, aa_threshold, aaa_threshold, size_label)


def _display_ratio(ratio: float) -> float:
    """Truncate contrast ratio to 2 decimal places toward zero (WCAG never rounds up)."""
    return math.floor((ratio + RATIO_EPS) * 100.0) / 100.0


def format_result(result: Result) -> str:
    aaa_threshold = result.aaa_threshold
    size_label = result.size_label or thresholds(result.size)[2]
    shown_ratio = _display_ratio(result.ratio)
    lines = [
        f"{result.label}",
        f"  fg {result.fg.hex()}  bg {result.bg.hex()}  size: {size_label}",
        f"  contrast: {shown_ratio:.2f}:1",
        f"  AA ({result.threshold:.1f}:1): {'PASS' if result.aa else 'FAIL'}",
    ]
    if math.isnan(aaa_threshold):
        lines.append("  AAA: not applicable to non-text content")
    else:
        lines.append(f"  AAA ({aaa_threshold:.1f}:1): {'PASS' if result.aaa else 'FAIL'}")
    return "\n".join(lines)


def _resolve_theme_tokens(raw_map: dict[str, str]) -> dict[str, str]:
    cache: dict[str, str | None] = {}

    def resolve_expr(expr: str, stack: frozenset[str]) -> str | object | None:
        out: list[str] = []
        idx = 0
        length = len(expr)
        while idx < length:
            m = CSS_VAR_CALL_RE.search(expr, idx)
            if not m:
                out.append(expr[idx:])
                break
            out.append(expr[idx : m.start()])
            # Find matching ')' for var(...).
            depth = 1
            scan = m.end()
            comma_pos = -1
            while scan < length and depth > 0:
                c = expr[scan]
                if c == "(":
                    depth += 1
                elif c == ")":
                    depth -= 1
                elif c == "," and depth == 1 and comma_pos == -1:
                    comma_pos = scan
                scan += 1
            if depth != 0:
                return None
            if comma_pos == -1:
                name = expr[m.end() : scan - 1].strip()
                fallback: str | None = None
            else:
                name = expr[m.end() : comma_pos].strip()
                fallback = expr[comma_pos + 1 : scan - 1].strip()
            if not CSS_CUSTOM_PROP_RE.fullmatch(name):
                return None
            val = resolve_prop(name, stack)
            if val is _CSS_CYCLE:
                # Per CSS Custom Properties Level 1 §3, cyclic properties are
                # guaranteed-invalid and must not apply fallback values.
                return _CSS_CYCLE
            if val is None:
                if fallback is None or not fallback:
                    return None
                val = resolve_expr(fallback, stack)
                if val is _CSS_CYCLE or val is None:
                    return val
            assert isinstance(val, str)
            out.append(val)
            idx = scan
        result = "".join(out).strip()
        return result or None

    def resolve_prop(prop: str, stack: frozenset[str]) -> str | object | None:
        if prop in stack:
            return _CSS_CYCLE
        if prop in cache:
            return cache[prop]
        raw_val = raw_map.get(prop)
        if raw_val is None:
            return None
        val = resolve_expr(raw_val, stack | {prop})
        if val is not _CSS_CYCLE:
            assert val is None or isinstance(val, str)
            cache[prop] = val
        return val

    resolved: dict[str, str] = {}
    for prop in raw_map:
        val = resolve_prop(prop, frozenset())
        if isinstance(val, str):
            resolved[prop] = val
    return resolved


def _selector_targets(header: str) -> list[str]:
    targets: list[str] = []
    has_light = False
    has_dark = False
    for selector in header.split(","):
        compact = re.sub(r"\s+", "", selector).replace("'", '"')
        if compact == ":root":
            has_light = True
        elif compact in (
            '[data-theme="dark"]',
            "[data-theme=dark]",
            ':root[data-theme="dark"]',
            ":root[data-theme=dark]",
        ):
            has_dark = True
    if has_light:
        targets.append("light")
    if has_dark:
        targets.append("dark")
    return targets


def _is_layer_at_rule(header: str) -> bool:
    low = header.lstrip().lower()
    return low == "@layer" or (low.startswith("@layer") and low[6:7].isspace())


def _css_theme_tokens(css_text: str) -> dict[str, dict[str, str]]:
    """Extract custom properties for :root (light) and dark-theme selectors."""
    theme_maps: dict[str, dict[str, str]] = {"light": {}, "dark": {}}
    stack: list[str] = []
    buffer: list[str] = []
    in_quote = ""
    i = 0
    n = len(css_text)

    def record_declaration() -> None:
        decl = "".join(buffer).strip()
        buffer.clear()
        if not stack or not decl.startswith("--") or ":" not in decl:
            return
        if not all(_is_layer_at_rule(parent) for parent in stack[:-1]):
            return
        targets = _selector_targets(stack[-1])
        if not targets:
            return
        prop, val = decl.split(":", 1)
        prop = prop.strip()
        val = val.strip()
        if not CSS_CUSTOM_PROP_RE.fullmatch(prop) or not val:
            return
        for theme in targets:
            theme_maps[theme][prop] = val

    while i < n:
        ch = css_text[i]
        if in_quote:
            buffer.append(ch)
            if ch == "\\" and i + 1 < n:
                buffer.append(css_text[i + 1])
                i += 2
                continue
            if ch == in_quote:
                in_quote = ""
            i += 1
            continue
        if ch == "/" and i + 1 < n and css_text[i + 1] == "*":
            end = css_text.find("*/", i + 2)
            if end == -1:
                raise ValueError("Unclosed CSS comment in tokens stylesheet")
            buffer.append(" ")
            i = end + 2
            continue
        if ch in ("'", '"'):
            in_quote = ch
            buffer.append(ch)
            i += 1
            continue
        if ch == "{":
            stack.append("".join(buffer).strip())
            buffer.clear()
        elif ch == "}":
            if not stack:
                raise ValueError("Unexpected '}' in tokens stylesheet")
            record_declaration()
            stack.pop()
        elif ch == ";":
            record_declaration()
        else:
            buffer.append(ch)
        i += 1

    if in_quote:
        raise ValueError("Unclosed CSS string in tokens stylesheet")
    if stack:
        raise ValueError("Unclosed '{' block in tokens stylesheet")

    # Dark theme inherits :root primitives and light tokens unless overridden.
    merged_dark = dict(theme_maps["light"])
    merged_dark.update(theme_maps["dark"])
    theme_maps["dark"] = merged_dark

    return {theme: _resolve_theme_tokens(raw_map) for theme, raw_map in theme_maps.items()}


def load_pairs(path: str, tokens_path: str | None = None) -> list[dict]:
    if path == "-":
        data = json.load(sys.stdin)
    else:
        with open(path, encoding="utf-8") as handle:
            data = json.load(handle)

    combinations: list[dict] = []
    if isinstance(data, dict):
        raw_combinations = data.get("combinations")
        if raw_combinations is not None:
            if not isinstance(raw_combinations, list):
                raise TypeError("Pairs file 'combinations' must be a JSON list")
            combinations = raw_combinations
        data = data.get("pairs", data.get("colors"))
        if data is None:
            raise ValueError("Pairs file object needs a 'pairs' or 'colors' list")
    if not isinstance(data, list):
        raise TypeError("Pairs file must be a JSON list or an object with a 'pairs' list")

    items: list[dict] = []
    for index, item in enumerate(data):
        if not isinstance(item, dict):
            raise TypeError(f"Pair {index} is not an object")
        if "fg" not in item or "bg" not in item:
            raise ValueError(f"Pair {index} needs 'fg' and 'bg'")
        items.append(item)

    resolved_tokens: dict[str, dict[str, str]] | None = None
    if tokens_path is not None:
        with open(tokens_path, encoding="utf-8") as handle:
            resolved_tokens = _css_theme_tokens(handle.read())

    if combinations:
        if resolved_tokens is None:
            print(
                f"warning: skipping {len(combinations)} semantic combination(s); "
                "pass --tokens <tokens.css> to validate them too",
                file=sys.stderr,
            )
        else:
            for index, combo in enumerate(combinations):
                if not isinstance(combo, dict):
                    raise TypeError(f"Combination {index} is not an object")
                for field in ("label", "theme", "fg", "bg", "size"):
                    if (
                        field not in combo
                        or not isinstance(combo[field], str)
                        or not combo[field].strip()
                    ):
                        raise ValueError(
                            f"Combination {index} needs non-empty string field {field!r}"
                        )
                theme = combo["theme"].strip()
                if theme not in resolved_tokens:
                    raise ValueError(f"Combination {index} has unknown theme {theme!r}")
                fg_token = combo["fg"].strip()
                bg_token = combo["bg"].strip()
                fg_val = resolved_tokens[theme].get(fg_token)
                if fg_val is None:
                    raise ValueError(
                        f"Combination {index} ({combo['label']!r}): unresolved {theme} token {fg_token!r}"
                    )
                bg_val = resolved_tokens[theme].get(bg_token)
                if bg_val is None:
                    raise ValueError(
                        f"Combination {index} ({combo['label']!r}): unresolved {theme} token {bg_token!r}"
                    )
                entry: dict[str, str] = {
                    "label": combo["label"],
                    "fg": fg_val,
                    "bg": bg_val,
                    "size": combo["size"],
                }
                if "backdrop" in combo and combo["backdrop"] is not None:
                    if not isinstance(combo["backdrop"], str) or not combo["backdrop"].strip():
                        raise ValueError(
                            f"Combination {index} ({combo['label']!r}): 'backdrop' must be a non-empty string"
                        )
                    bd_raw = combo["backdrop"].strip()
                    if bd_raw.startswith("--"):
                        bd_val = resolved_tokens[theme].get(bd_raw)
                        if bd_val is None:
                            raise ValueError(
                                f"Combination {index} ({combo['label']!r}): unresolved {theme} token {bd_raw!r}"
                            )
                        entry["backdrop"] = bd_val
                    else:
                        entry["backdrop"] = bd_raw
                items.append(entry)

    if not items:
        raise ValueError("Pairs file contains no color pairs")
    return items


def run_pairs(items: Iterable[dict], backdrop: Color = WHITE) -> list[Result]:
    results = []
    for item in items:
        label = str(item.get("label") or f"{item['fg']} on {item['bg']}")
        size = str(item.get("size", "normal"))
        pair_backdrop = backdrop
        if "backdrop" in item and item["backdrop"] is not None:
            if not isinstance(item["backdrop"], str):
                raise TypeError(f"Pair {label!r} 'backdrop' must be a color string")
            pair_backdrop = parse_opaque_backdrop(item["backdrop"])
        results.append(
            check_pair(
                parse_color(str(item["fg"])),
                parse_color(str(item["bg"])),
                label,
                size,
                backdrop=pair_backdrop,
            )
        )
    return results


def self_test() -> int:
    cases = [
        ("black on white", "#000000", "#ffffff", "normal", WHITE, 21.0, True),
        ("white on black", "#ffffff", "#000000", "normal", WHITE, 21.0, True),
        ("#767676 on white", "#767676", "#ffffff", "normal", WHITE, 4.54, True),
        ("#777777 on white", "#777777", "#ffffff", "normal", WHITE, 4.47, False),
        ("large gray on white", "#777777", "#ffffff", "large", WHITE, 4.47, True),
        ("blue on white", "#0000ff", "#ffffff", "normal", WHITE, 8.59, True),
        ("alpha black on white", "#00000080", "#ffffff", "normal", WHITE, 4.00, False),
        (
            "oklch ink on paper",
            "oklch(0.22 0.02 80)",
            "oklch(0.97 0.01 80)",
            "normal",
            WHITE,
            15.88,
            True,
        ),
        ("oklab black on white", "oklab(0 0 0)", "oklab(1 0 0)", "normal", WHITE, 21.0, True),
        (
            "white on dark translucent (dark backdrop)",
            "#ffffff",
            "rgb(0 0 0 / 50%)",
            "normal",
            parse_color("#12110f"),
            19.96,
            True,
        ),
    ]
    failures = 0
    for label, fg, bg, size, backdrop, expected, should_pass in cases:
        result = check_pair(parse_color(fg), parse_color(bg), label, size, backdrop=backdrop)
        ratio_ok = abs(result.ratio - expected) < 0.05
        pass_ok = result.aa == should_pass
        status = "ok" if ratio_ok and pass_ok else "FAIL"
        if status == "FAIL":
            failures += 1
        print(
            f"{status}: {label}: {_display_ratio(result.ratio):.2f}:1 "
            f"(expected {expected:.2f}, AA={'PASS' if result.aa else 'FAIL'})"
        )
    return 1 if failures else 0


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        description="Check WCAG 2.2 contrast for foreground/background color pairs.",
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog=__doc__,
    )
    parser.add_argument("fg", nargs="?", help="Foreground color")
    parser.add_argument("bg", nargs="?", help="Background color")
    parser.add_argument("--label", default=None, help="Human-readable pair label")
    parser.add_argument(
        "--size",
        default=None,
        choices=["normal", "large", "ui"],
        help="Text size or non-text UI (default: normal)",
    )
    parser.add_argument(
        "--backdrop",
        metavar="COLOR",
        default=None,
        help="Opaque backdrop color for translucent backgrounds (default: #ffffff)",
    )
    parser.add_argument("--pairs", metavar="FILE", help="JSON file of color pairs, or - for stdin")
    parser.add_argument(
        "--tokens",
        metavar="CSS",
        default=None,
        help="CSS token sheet used with --pairs to resolve semantic combinations",
    )
    parser.add_argument("--json", action="store_true", help="Machine-readable output")
    parser.add_argument(
        "--quiet",
        action="store_true",
        help="Only print failures and a summary",
    )
    parser.add_argument(
        "--check",
        action="store_true",
        help="Exit 1 if any pair fails its AA threshold",
    )
    parser.add_argument("--self-test", action="store_true", help="Run built-in sanity checks")
    return parser


def main(argv: Sequence[str] | None = None) -> int:
    parser = build_parser()
    args = parser.parse_args(argv)

    if args.self_test:
        if args.backdrop is not None:
            parser.error("Cannot combine --self-test with --backdrop")
        return self_test()

    if args.pairs is not None:
        if args.fg is not None or args.bg is not None:
            parser.error("Cannot combine --pairs with positional fg/bg colors")
        if args.label is not None or args.size is not None:
            parser.error("Cannot combine --pairs with --label or --size")
    elif args.tokens is not None:
        parser.error("--tokens requires --pairs")

    try:
        backdrop = parse_opaque_backdrop(args.backdrop) if args.backdrop is not None else WHITE
        if args.pairs is not None:
            if not args.pairs:
                raise ValueError("Empty --pairs path")
            if args.tokens is not None and not args.tokens:
                raise ValueError("Empty --tokens path")
            results = run_pairs(load_pairs(args.pairs, tokens_path=args.tokens), backdrop=backdrop)
        else:
            if not args.fg or not args.bg:
                parser.error("Provide fg and bg, or use --pairs")
            label = args.label or f"{args.fg} on {args.bg}"
            size = args.size or "normal"
            results = [
                check_pair(
                    parse_color(args.fg),
                    parse_color(args.bg),
                    label,
                    size,
                    backdrop=backdrop,
                )
            ]
    except (ValueError, TypeError, OSError, json.JSONDecodeError) as error:
        print(f"error: {error}", file=sys.stderr)
        return 2

    if args.json:
        payload = [
            {
                "label": result.label,
                "fg": result.fg.hex(),
                "bg": result.bg.hex(),
                "size": result.size,
                "ratio": _display_ratio(result.ratio),
                "aa": result.aa,
                "aaa": None if math.isnan(result.aaa_threshold) else result.aaa,
                "aa_threshold": result.threshold,
            }
            for result in results
        ]
        print(json.dumps(payload, indent=2))
    else:
        for result in results:
            if args.quiet and result.aa:
                continue
            print(format_result(result))
        if args.quiet or len(results) > 1:
            passed = sum(1 for r in results if r.aa)
            failed = len(results) - passed
            print(f"\nSummary: {passed} pass, {failed} fail (AA)")

    if args.check and any(not result.aa for result in results):
        return 1
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
