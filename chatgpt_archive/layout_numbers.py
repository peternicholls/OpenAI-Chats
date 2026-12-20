"""Bounded numeric and formatting patterns in saved comparison cards."""

import json
import math
import re
from decimal import ROUND_HALF_UP, Decimal

from chatgpt_archive.static_figure import _coordinate

_LIMIT = 10**15
_REF = r"[A-Za-z_]\w*(?:\.\w+|\[\d\])?"
_WIDTH = re.compile(r"\bwidth=\{`\$\{([^{}]{1,160})\}%`\}")
_IF = re.compile(r"\{#if ([^{}]{1,120})\}((?:(?!\{#if |\{/if\})[\s\S])*)\{/if\}")


def layout_rows(expression: str) -> list:
    """Allow short literal rows, numeric ratios and missing observations."""
    if len(expression) > 8192:
        raise ValueError("Layout data too long")

    def literal(m: re.Match) -> str:
        value = m[0]
        if value.startswith('"'):
            return value
        if value.startswith("."):
            return "0" + value
        if "/" in value:
            a, b = value.split("/")
            return str(int(a) / int(b))
        return '"' + value + '"'

    # Match quoted strings first so dates, times and ratios in labels stay literal.
    normalized = re.sub(
        r'"(?:[^"\\]|\\.)*"|(?<=[{,])[A-Za-z_]\w*(?=:)|(?<=[,:\[])\.\d+|(?<=[,:\[])\d{1,15}/\d{1,15}',
        literal,
        expression,
    )
    rows = json.loads(normalized)
    if not isinstance(rows, list) or not 1 <= len(rows) <= 128:
        raise ValueError("Invalid row count")
    for row in rows:
        if isinstance(row, dict) and any(
            not re.fullmatch(r"[A-Za-z_]\w*", k) for k in row
        ):
            raise ValueError("Invalid field name")
        fields = (
            row.values()
            if isinstance(row, dict)
            else row
            if isinstance(row, list)
            else [row]
        )
        if not 1 <= len(fields) <= 8:
            raise ValueError("Invalid row width")
        for v in fields:
            if (
                v is None
                or type(v) is bool
                or (type(v) in (int, float) and math.isfinite(v) and abs(v) <= _LIMIT)
            ):
                continue
            if not isinstance(v, str) or not re.fullmatch(
                r"[\w# .,·/–$=;:()%+—’&§£!?@’‘“”'~-]{0,400}", v
            ):
                raise ValueError("Unsupported field")
    return rows


def _number(expr: str, fields: dict) -> float:
    bounded = re.fullmatch(r"Math\.(min|max)\((\d*\.?\d+),([^,]{1,115})\)", expr)
    if bounded:
        fn = min if bounded[1] == "min" else max
        return fn(float(bounded[2]), _number(bounded[3], fields))
    if not re.fullmatch(r"[\w.\[\]()+*/ -]{1,160}", expr):
        raise ValueError("Unsupported arithmetic")
    # Replace references by local numeric names, never by executable text.
    scope = {}

    def replace(m: re.Match) -> str:
        value = fields.get(m[0])
        if type(value) not in (int, float):
            raise ValueError("Expected numeric field")
        key = f"v{len(scope)}"
        scope[key] = value
        return key

    return _coordinate(re.sub(_REF, replace, expr), scope, limit=_LIMIT)


def percentage_widths(source: str, fields: dict) -> str:
    def width(m: re.Match) -> str:
        n = _number(m[1], fields)
        if not 0 <= n <= 100 + 1e-9:
            raise ValueError("Invalid percentage")
        text = f"{min(100, n):.8f}".rstrip("0").rstrip(".")
        return f'width="{text}%"'

    return _WIDTH.sub(width, source)


def _condition(test: str, fields: dict) -> bool:
    if "||" in test:
        tests = test.split("||")
        if len(tests) > 6:
            raise ValueError("Too many conditions")
        return any(_condition(item, fields) for item in tests)
    suffix = re.fullmatch(r'(\w+\.\w+)\.endsWith\("/"\)', test)
    if suffix and isinstance(fields.get(suffix[1]), str):
        return fields[suffix[1]].endswith("/")
    modulus = re.fullmatch(r"(\w+)%(\d{1,2})===(\d{1,2})", test)
    if modulus and type(fields.get(modulus[1])) is int:
        return fields[modulus[1]] % int(modulus[2]) == int(modulus[3])
    m = re.fullmatch(f"({_REF})(?:(===|!==|>=|<=|>|<)(.+))?", test)
    if (
        m
        and m[1] not in fields
        and not m[2]
        and "." in m[1]
        and any(k.startswith(m[1].split(".")[0] + ".") for k in fields)
    ):
        return False
    if not m or m[1] not in fields:
        raise ValueError("Unknown condition")
    left = fields[m[1]]
    if not m[2]:
        return bool(left)
    right = json.loads("0" + m[3] if m[3].startswith(".") else m[3])
    if m[2] in {"===", "!=="}:
        return (left == right) == (m[2] == "===")
    if type(left) not in (float, int) or type(right) not in (float, int):
        raise ValueError("Expected numeric comparison")
    return {
        ">=": left >= right,
        "<=": left <= right,
        ">": left > right,
        "<": left < right,
    }[m[2]]


def _format(expr: str, fields: dict) -> str:
    default = re.fullmatch(r'(.+?)(\?\?|\|\|)"—"', expr)
    if default:
        if default[1] not in fields:
            raise ValueError("Invalid default")
        value = fields[default[1]]
        return (
            "—" if value is None or (default[2] == "||" and not value) else str(value)
        )
    for _ in range(4):
        if "?" not in expr:
            break
        condition, choices = expr.split("?", 1)
        yes, sep, no = choices.partition(":")
        if not sep:
            raise ValueError("Invalid choices")
        expr = yes if _condition(condition, fields) else no
        if re.fullmatch(r'"[\w# .+≈£—-]{0,100}"', expr):
            return expr[1:-1]
    if expr in fields and fields[expr] is not None:
        return str(fields[expr])
    if expr.endswith(".toLocaleString()"):
        expr = expr.removesuffix(".toLocaleString()") + '.toLocaleString("en-GB")'
    if expr.endswith('.toLocaleString("en-GB")'):
        n = _number(expr.removesuffix('.toLocaleString("en-GB")'), fields)
        if not n.is_integer():
            raise ValueError("Expected count")
        return f"{int(n):,}"
    fixed = re.fullmatch(r'(.+)\.toFixed\(([0-6])\)(?:\+"([mMkK])")?', expr)
    if fixed:
        n = _number(fixed[1], fields)
        precision = int(fixed[2])
        value = Decimal.from_float(n).quantize(
            Decimal(1).scaleb(-precision), rounding=ROUND_HALF_UP
        )
        return f"{value:.{precision}f}" + (fixed[3] or "")
    pad = re.fullmatch(r'String\(([\w+* -]{1,24})\)\.padStart\(([1-6]),"0"\)', expr)
    if pad:
        return str(int(_number(pad[1], fields))).zfill(int(pad[2]))
    if expr.startswith("Math.round(") and expr.endswith(")"):
        return str(math.floor(_number(expr[11:-1], fields) + 0.5))
    if any(op in expr for op in "+-*/"):
        return format(_number(expr, fields), ".12g")
    raise ValueError("Unsupported layout expression")


def expand_row(body: str, fields: dict) -> str:
    def branch(m: re.Match) -> str:
        yes, _, no = m[2].partition("{:else}")
        return yes if _condition(m[1], fields) else no

    for _ in range(4):
        if "{#if " not in body:
            break
        body = _IF.sub(branch, body)
    body = percentage_widths(body, fields)

    def replace(m: re.Match) -> str:
        expr = m[2]
        if expr.isdigit() or expr == "true":
            return m[0]
        value = _format(expr, fields)
        return f'="{value}"' if m[1] else value

    return re.sub(r"(=?)\{([^{}]{1,180})\}", replace, body)
