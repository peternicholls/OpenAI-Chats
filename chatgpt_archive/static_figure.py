"""Reduce saved SVG figures to a bounded, resource-free image."""

import ast
import base64
import json
import math
import re
import xml.etree.ElementTree as ET
from dataclasses import dataclass

from chatgpt_archive.diagram_spacing import improve_spacing

SVG_BLOCK = re.compile(r"<svg(?=[\s>])[^<>]{0,512}>.{0,32768}?</svg\s*>", re.DOTALL)
_NAMESPACE = "{http://www.w3.org/2000/svg}"
_STYLE = {
    "fill",
    "transform",
    "stroke",
    "opacity",
    "stroke-width",
    "stroke-dasharray",
    "stroke-dashoffset",
    "stroke-linejoin",
    "stroke-linecap",
    "stroke-opacity",
    "fill-opacity",
    "font-size",
    "font-weight",
    "text-anchor",
}
_GEOMETRY = {
    "svg": {"viewBox", "width", "height"},
    "g": {"marker-end", "clip-path"},
    "clipPath": {"id"},
    "defs": set(),
    "marker": {"id", "markerWidth", "markerHeight", "refX", "refY", "orient"},
    "ellipse": {"cx", "cy", "rx", "ry"},
    "path": {"d", "marker-end"},
    "line": {"x1", "y1", "x2", "y2", "marker-end"},
    "circle": {"cx", "cy", "r", "pathLength"},
    "rect": {"x", "y", "width", "height", "rx", "ry"},
    "polyline": {"points"},
    "polygon": {"points"},
    "text": {"x", "y"},
}
_ALIASES = {
    "clipPath": "clip-path",
    "markerEnd": "marker-end",
    "strokeWidth": "stroke-width",
    "strokeDashoffset": "stroke-dashoffset",
    "strokeLinecap": "stroke-linecap",
    "strokeLinejoin": "stroke-linejoin",
    "strokeDasharray": "stroke-dasharray",
    "strokeOpacity": "stroke-opacity",
    "fillOpacity": "fill-opacity",
    "fontSize": "font-size",
    "fontWeight": "font-weight",
    "textAnchor": "text-anchor",
}


def _valid_value(name: str, value: str) -> bool:
    if name == "stroke-linejoin":
        return value in {"round", "miter", "bevel"}
    if name == "stroke-linecap":
        return value in {"round", "square", "butt"}
    if name == "transform" and re.fullmatch(
        r"translate\(-?\d+(?:\.\d+)?[ ,]-?\d+(?:\.\d+)?\)", value
    ):
        return True
    if name == "transform":
        return bool(re.fullmatch(r"rotate\(-?\d+(?:\.\d+)?(?: -?\d+ -?\d+)?\)", value))
    if name == "orient":
        return value == "auto"
    if name == "id":
        return bool(re.fullmatch(r"[a-zA-Z][\w-]{0,48}", value))
    if name in {"marker-end", "clip-path"}:
        return bool(re.fullmatch(r"url\(#[a-zA-Z][\w-]{0,48}\)", value))
    if name in {"height", "width"} and re.fullmatch(r"\d{1,3}px", value):
        return True
    if name == "viewBox":
        numbers = re.split(r"[\s,]+", value.strip())
        if len(numbers) != 4 or not all(
            re.fullmatch(r"-?(?:\d+(?:\.\d*)?|\.\d+)", n) for n in numbers
        ):
            return False
        x, y, w, h = map(float, numbers)
        return max(abs(x), abs(y), w, h) <= 1e6 and w > 0 and h > 0
    if name in {"fill", "stroke"}:
        return bool(
            re.fullmatch(
                r"none|white|currentColor|#(?:[0-9a-fA-F]{3,4}|[0-9a-fA-F]{6}|[0-9a-fA-F]{8})",
                value,
            )
        )
    if name == "text-anchor":
        return value in {"start", "middle", "end"}
    if name == "font-weight":
        return value in {"normal", "bold"} or bool(re.fullmatch(r"[1-9]00", value))
    if name == "d":
        return bool(re.fullmatch(r"[MmZzLlHhVvCcSsQqTtAaEe0-9+.,\s-]+", value))
    return bool(re.fullmatch(r"[0-9+.,%\s-]+", value))


_BINARY = {
    ast.Add: lambda a, b: a + b,
    ast.Sub: lambda a, b: a - b,
    ast.Mult: lambda a, b: a * b,
    ast.Div: lambda a, b: a / b,
    ast.Mod: lambda a, b: a % b,
}
_MATH = {
    "floor": math.floor,
    "sin": math.sin,
    "cos": math.cos,
    "sqrt": math.sqrt,
    "abs": abs,
}


_FIELD = re.compile(r"([A-Za-z_]\w*)(?:\.(\w+))?(?:\[(\d)\])?")


def _field(expression: str, scope: dict):
    """Only literal field names and non-negative, single-digit row offsets."""
    match = _FIELD.fullmatch(expression)
    if not match:
        return None
    name, key, index = match.groups()
    row = scope.get(name)
    if key:
        if not isinstance(row, dict):
            raise ValueError("Expected row object")
        row = row.get(key)
    if index is not None:
        if not isinstance(row, list) or int(index) >= len(row):
            raise ValueError("Unknown diagram column")
        return row[int(index)]
    return row


def _coordinate(expression: str, values: dict, *, limit: float = 1e6) -> float:
    """Interpret a small arithmetic grammar for exported SVG coordinates."""
    if len(expression) > 180:
        raise ValueError("Expression too long")
    tree = ast.parse(expression.replace("Math.", "math."), mode="eval")
    if sum(1 for _ in ast.walk(tree)) > 60:
        raise ValueError("Expression too complex")

    def visit(node: ast.AST) -> float:
        if isinstance(node, ast.Constant) and type(node.value) in (int, float):
            result = float(node.value)
        elif isinstance(node, ast.Name) and type(values.get(node.id)) in (int, float):
            result = float(values[node.id])
        elif isinstance(node, ast.Subscript) and isinstance(node.value, ast.Name):
            if (
                not isinstance(node.slice, ast.Constant)
                or type(node.slice.value) is not int
            ):
                raise ValueError("Expected a literal column")
            number = _field(f"{node.value.id}[{node.slice.value}]", values)
            if type(number) not in (int, float):
                raise ValueError("Expected a numeric column")
            result = float(number)
        elif isinstance(node, ast.Attribute) and isinstance(node.value, ast.Name):
            obj = values.get(node.value.id)
            if node.value.id == "math" and node.attr == "PI":
                result = math.pi
            elif isinstance(obj, dict) and type(obj.get(node.attr)) in (int, float):
                result = float(obj[node.attr])
            else:
                raise ValueError("Unsupported coordinate")
        elif isinstance(node, ast.BinOp) and type(node.op) in _BINARY:
            result = _BINARY[type(node.op)](visit(node.left), visit(node.right))
        elif isinstance(node, ast.UnaryOp) and isinstance(
            node.op, (ast.UAdd, ast.USub)
        ):
            result = visit(node.operand) * (-1 if isinstance(node.op, ast.USub) else 1)
        elif (
            isinstance(node, ast.Call)
            and isinstance(node.func, ast.Attribute)
            and isinstance(node.func.value, ast.Name)
            and node.func.value.id == "math"
            and node.func.attr in ("min", "max")
            and len(node.args) == 2
            and not node.keywords
        ):
            fn = min if node.func.attr == "min" else max
            result = fn(visit(node.args[0]), visit(node.args[1]))
        elif (
            isinstance(node, ast.Call)
            and isinstance(node.func, ast.Attribute)
            and isinstance(node.func.value, ast.Name)
            and node.func.value.id == "math"
            and node.func.attr in _MATH
            and len(node.args) == 1
            and not node.keywords
        ):
            result = _MATH[node.func.attr](visit(node.args[0]))
        else:
            raise ValueError("Unsupported coordinate")
        if not math.isfinite(result) or abs(result) > limit:
            raise ValueError("Coordinate outside limits")
        return result

    return visit(tree.body)


_EACH = re.compile(
    r"\{#each (.*?) as ([A-Za-z_]\w*(?:,[A-Za-z_]\w*)?)\}([\s\S]*?)\{/each\}"
)
_RANGE = re.compile(r"Array\.from\(\{length:(\d+)\},\(_,([A-Za-z_]\w*)\)=>\2\)")
_OBJECT_RANGE = re.compile(
    r"Array\.from\(\{length:(\d+)\},\(_,([A-Za-z_]\w*)\)=>\(\{(.*)\}\)\)"
)


def literal_rows(expression: str, *, svg: bool = False) -> list:
    """Read bounded literal records, short labels or flat SVG coordinate rows."""
    quoted = re.sub(r"([,{])([a-zA-Z][a-zA-Z0-9]*):", r'\1"\2":', expression)
    quoted = re.sub(r"(?<=:)(-?)\.(?=\d)", r"\g<1>0.", quoted)
    rows = json.loads(quoted)
    if not isinstance(rows, list) or not 1 <= len(rows) <= 128:
        raise ValueError("Invalid row count")
    for row in rows:
        fields = row.values() if isinstance(row, dict) else [row]
        if svg and isinstance(row, list):
            fields = row
        if len(fields) > 8:
            raise ValueError("Too many fields")
        for field in fields:
            if svg and type(field) is bool:
                continue
            if (
                svg
                and isinstance(row, dict)
                and isinstance(field, list)
                and 1 <= len(field) <= 8
                and all(
                    isinstance(v, str)
                    and re.fullmatch(r"[\w# .,·/–%&():+—-]{0,160}", v)
                    for v in field
                )
            ):
                continue
            if (
                svg
                and type(field) is float
                and math.isfinite(field)
                and abs(field) <= 10000
            ):
                continue
            if type(field) is int and abs(field) <= 10000:
                continue
            if not isinstance(field, str) or not re.fullmatch(
                r"[\w# .,·/–%&():+—-]{0,160}"
                if svg
                else r"[\w# .,·/–$=;:()%+—’-]{1,160}",
                field,
            ):
                raise ValueError("Unsupported label")
    return rows


def _condition(test: str, scope: dict) -> bool:
    """Only literal comparisons or optional flags, with a bounded disjunction."""
    if test.startswith("(") and test.endswith(")"):
        test = test[1:-1]
    parts = test.split("||")
    if len(parts) > 8:
        raise ValueError("Condition too long")
    matches = []
    for part in parts:
        comparison = re.fullmatch(r"([\w.\[\]]+)(===|<|>)(-?\d{1,6})", part)
        if comparison:
            left = _field(comparison[1], scope)
            if type(left) not in (float, int):
                raise ValueError("Invalid comparison")
            right = int(comparison[3])
            matches.append(
                {"===": left == right, "<": left < right, ">": left > right}[
                    comparison[2]
                ]
            )
        elif _FIELD.fullmatch(part) and re.split(r"[.\[]", part)[0] in scope:
            flag = _field(part, scope)
            if flag is not None and type(flag) not in (bool, str):
                raise ValueError("Invalid flag")
            matches.append(bool(flag))
        else:
            raise ValueError("Unsupported comparison")
    return any(matches)


def _svg_attribute(name: str, formula: str, scope: dict) -> str:
    for _ in range(3):
        if "?" not in formula:
            break
        condition, choices = formula.split("?", 1)
        options = choices.split(":", 1)
        if len(options) != 2:
            raise ValueError("Invalid alternatives")
        val = options[0 if _condition(condition, scope) else 1]
        if name == "markerEnd" and val == "undefined":
            return ""
        if (
            val.startswith('"')
            and val.endswith('"')
            and name in {"markerEnd", "fill", "stroke", "strokeDasharray"}
        ):
            result = val[1:-1]
            if not _valid_value(_ALIASES.get(name, name), result):
                raise ValueError("Invalid paint")
            return f'{name}="{result}"'
        formula = val
    field = _field(formula, scope)
    if isinstance(field, str):
        if name not in {"fill", "stroke"} or not _valid_value(name, field):
            raise ValueError("Unsupported colour field")
        result = field
    else:
        result = format(_coordinate(formula, scope), ".12g")
    return f'{name}="{result}"'


def bind_point_series(svg: str, rows: str) -> str:
    """Resolve a numeric point list and its SVG polyline without running map()."""
    points = literal_rows(rows, svg=True)
    if any(
        not isinstance(p, dict) or any(type(v) not in (int, float) for v in p.values())
        for p in points
    ):
        raise ValueError("Invalid point data")

    def polyline(match: re.Match) -> str:
        variable, x, y = match.groups()
        values = []
        for p in points:
            scope = {variable: p}
            values.append(f"{_coordinate(x, scope):.8f},{_coordinate(y, scope):.8f}")
        return 'points="' + " ".join(values) + '"'

    svg = re.sub(
        r'points=\{points\.map\((\w+)=>`\$\{([^{}]{1,100})\},\$\{([^{}]{1,100})\}`\)\.join\(" "\)\}',
        polyline,
        svg,
        count=1,
    )
    return svg.replace("{#each points as ", "{#each " + rows + " as ", 1)


def _expand_figure(source: str) -> str | None:
    """Expand bounded numeric SVG templates without executing exported code."""

    def expand(match: re.Match) -> str:
        expression, names, template = match.groups()
        names = names.split(",")
        values: list
        simple = _RANGE.fullmatch(expression)
        objects = _OBJECT_RANGE.fullmatch(expression)
        length = re.fullmatch(r"Array\.from\(\{length:(\d+)\}\)", expression)
        if simple or length:
            count = int((simple or length)[1])
            if count > 128:
                raise ValueError("Too many points")
            values = list(range(count))
        elif objects:
            count = int(objects[1])
            if count > 128:
                raise ValueError("Too many points")
            fields = {}
            for field in objects[3].split(","):
                key, separator, formula = field.partition(":")
                if not separator or not re.fullmatch(r"[A-Za-z_]\w*", key):
                    raise ValueError("Invalid point")
                fields[key] = formula
            if len(fields) > 8:
                raise ValueError("Too many point fields")
            values = [
                {
                    key: _coordinate(formula, {objects[2]: i})
                    for key, formula in fields.items()
                }
                for i in range(count)
            ]
        elif re.fullmatch(r"\[\s*-?\d+(?:\s*,\s*-?\d+){0,127}\s*\]", expression):
            values = [int(value) for value in expression[1:-1].split(",")]
        else:
            values = literal_rows(expression, svg=True)
        if len(values) * len(template) > 32768 or "{#each" in template:
            raise ValueError("Nested template")
        output = []
        for index, value in enumerate(values):
            scope = {names[0]: value}
            if len(names) == 2:
                scope[names[1]] = index

            def attribute(part: re.Match, scope=scope) -> str:
                name, formula = part.groups()
                return _svg_attribute(name, formula, scope)

            def path_data(part: re.Match, scope=scope) -> str:
                data = re.sub(
                    r"\$\{([^{}]+)\}",
                    lambda m: _svg_attribute("x", m[1], scope).split('"')[1],
                    part[1],
                )
                attr = part[0].split("=", 1)[0]
                if not _valid_value(_ALIASES.get(attr, attr), data):
                    raise ValueError("Invalid path template")
                return f'{attr}="{data}"'

            fragment = template
            if len(names) == 2 and "{#if " in fragment:
                fragment = re.sub(
                    r"\{#if "
                    + re.escape(names[1])
                    + r">(\d{1,3}) && "
                    + re.escape(names[1])
                    + r"<(\d{1,3})\}([\s\S]*?)\{/if\}",
                    lambda m, index=index: (
                        m[3] if int(m[1]) < index < int(m[2]) else ""
                    ),
                    fragment,
                )
            expanded_paths = re.sub(
                r"\b(?:d|strokeDasharray|transform)=\{`([^`]{1,512})`\}",
                path_data,
                fragment,
            )
            template_with_attributes = re.sub(
                r"(\w+)=\{([^{}]+)\}", attribute, expanded_paths
            )

            def label(part: re.Match, scope=scope) -> str:
                # Two label-only forms: an alphabetic sequence and literal lookup.
                letter = re.fullmatch(r"String\.fromCharCode\(65\+(\w+)\)", part[1])
                if letter:
                    i = scope.get(letter[1])
                    if type(i) is not int or not 0 <= i < 26:
                        raise ValueError("Invalid letter")
                    return chr(65 + i)
                lookup = re.fullmatch(
                    r"(\[\d{1,6}(?:,\d{1,6}){0,127}\])\[(\w+)\]", part[1]
                )
                if lookup:
                    i = scope.get(lookup[2])
                    data = json.loads(lookup[1])
                    if type(i) is not int or not 0 <= i < len(data):
                        raise ValueError("Invalid lookup")
                    return str(data[i])
                signed = re.fullmatch(r'(\w+)>0\?"\+"\+\1:\1', part[1])
                if signed:
                    number = _coordinate(signed[1], scope)
                    return ("+" if number > 0 else "") + format(number, "g")
                field = _field(part[1], scope)
                if isinstance(field, str):
                    return field.replace("&", "&amp;")
                fixed = re.fullmatch(r"([\w.]+)\.toFixed\(([0-6])\)", part[1])
                if fixed:
                    return format(_coordinate(fixed[1], scope), f".{fixed[2]}f")
                if part[1].endswith('?"+":""'):
                    return "+" if _condition(part[1].split("?")[0], scope) else ""
                return format(_coordinate(part[1], scope), ".12g")

            item = re.sub(
                r"\{([^{}]+)\}",
                label,
                template_with_attributes,
            )
            if len(item) > 32768 or sum(map(len, output)) + len(item) > 32768:
                raise ValueError("Expansion limit")
            output.append(item)
        return "".join(output)

    try:
        expanded = _EACH.sub(expand, source)
        expanded = re.sub(
            r"\b(x1?|x2|y1?|y2|cx|cy|r|width|height)=\{([0-9.+*/() -]{1,100})\}",
            lambda m: f'{m[1]}="{_coordinate(m[2], {}):.10g}"',
            expanded,
        )
        expanded = re.sub(r"(\w+)=\{(-?\d+(?:\.\d+)?)\}", r'\1="\2"', expanded)
        return expanded if len(expanded) <= 32_768 and "{" not in expanded else None
    except (ValueError, SyntaxError, ArithmeticError, RecursionError):
        return None


@dataclass(frozen=True)
class FigureImage:
    url: str
    description: str
    spaced_url: str | None


def _image_url(root: ET.Element) -> str:
    return "data:image/svg+xml;base64," + base64.b64encode(ET.tostring(root)).decode(
        "ascii"
    )


def static_figure(source: str, foreground: str = "#334155") -> FigureImage | None:
    """Return an isolated image URL only for allowlisted static geometry."""
    if len(source) > 12_000 or source.count("{#each") > 16:
        return None
    expanded = _expand_figure(source)
    if expanded is None:
        return None
    source = expanded
    if re.search(r"[{}]|<!|<\?|&(?!amp;)", source):
        return None
    try:
        root = ET.fromstring(source)
    except ET.ParseError:
        return None
    if root.tag.removeprefix(_NAMESPACE) != "svg":
        return None

    clips = set()
    clip_refs = set()
    markers = set()
    references = set()
    pending = [(root, 0)]
    count = 0
    while pending:
        node, depth = pending.pop()
        count += 1
        node.tag = node.tag.removeprefix(_NAMESPACE)
        if count > 128 or depth > 8 or node.tag not in _GEOMETRY:
            return None
        if node is not root and node.tag == "svg":
            return None
        attrs = {}
        for key, value in node.attrib.items():
            name = _ALIASES.get(key, key)
            if name not in _GEOMETRY[node.tag] | _STYLE or not _valid_value(
                name, value
            ):
                return None
            if name == "id":
                if value in markers or value in clips:
                    return None
                if node.tag == "clipPath":
                    clips.add(value)
                else:
                    markers.add(value)
            if name == "clip-path":
                clip_refs.add(value[5:-1])
            if name == "marker-end":
                references.add(value[5:-1])
            if name in attrs:
                return None
            attrs[name] = foreground if value == "currentColor" else value
        node.attrib = attrs
        if node.tag == "clipPath" and any(
            child.tag.removeprefix(_NAMESPACE) != "rect" or len(child) for child in node
        ):
            return None
        if node.tag == "marker" and any(
            child.tag.removeprefix(_NAMESPACE) != "path"
            or "markerEnd" in child.attrib
            or "marker-end" in child.attrib
            for child in node
        ):
            return None
        pending.extend((child, depth + 1) for child in node)
    if (
        not clip_refs <= clips
        or not references <= markers
        or "viewBox" not in root.attrib
    ):
        return None
    root.set("xmlns", "http://www.w3.org/2000/svg")
    root.set("font-family", "system-ui, sans-serif")
    # Local SVG image documents are isolated from the surrounding transcript.
    image_url = _image_url(root)
    labels = [
        node.text.strip()
        for node in root.iter("text")
        if node.text and node.text.strip()
    ]
    description = (
        "Static diagram showing " + ", ".join(labels) if labels else "Static diagram"
    )
    spaced_url = _image_url(root) if improve_spacing(root) else None
    return FigureImage(image_url, description[:300], spaced_url)
