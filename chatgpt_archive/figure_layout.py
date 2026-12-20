"""Parse a bounded subset of exported card layouts for transcript display."""

import re
import textwrap
from html.parser import HTMLParser

from chatgpt_archive.layout_numbers import expand_row, layout_rows, percentage_widths
from chatgpt_archive.static_figure import SVG_BLOCK, bind_point_series, static_figure

_ROOTS = {"card", "box", "grid", "row", "list", "caption", "badge"}
_TAGS = _ROOTS | {
    "chart-ref",
    "table",
    "table-row",
    "table-cell",
    "asyncimage",
    "col",
    "button",
    "text",
    "icon",
    "figure-ref",
    "title",
    "grid-item",
    "list-item",
    "divider",
    "spacer",
}
_VOID = {"chart-ref", "asyncimage", "figure-ref", "icon", "divider", "spacer"}
_TOKEN = re.compile(
    r"<(/?)(card|box|grid|row|list|caption|badge)(?=[\s/>])[^<>]{0,240}>"
)
_EACH_LAYOUT = re.compile(r"\{#each (\[.*?\]) as (\w+)(?:,(\w+))?\}([\s\S]*?)\{/each\}")


def layout_blocks(text: str, protected: list[tuple[int, int]]):
    """Scan balanced roots, including nested boxes and cards, in a single pass."""
    stack = []
    start = 0
    for token in _TOKEN.finditer(text):
        if any(a <= token.start() < b for a, b in protected):
            continue
        closing, name = token.groups()
        if token[0].endswith("/>"):
            continue
        if not stack:
            # Inline badges belong to Markdown, including at the start of a line.
            if name == "badge":
                continue
            if (
                closing
                or text[text.rfind("\n", 0, token.start()) + 1 : token.start()].strip()
            ):
                continue
            start = token.start()
        if not closing:
            stack.append(name)
        else:
            if stack[-1] == name:
                stack.pop()
            elif stack[0] == name:
                stack.clear()
            if not stack:
                yield start, token.end()
    if stack:
        yield start, len(text)


def _repeat(match: re.Match) -> str:
    expression, name, index, body = match.groups()
    rows = layout_rows(expression)
    if len(expression) > 8192 or len(rows) * len(body) > 60000 or "{#each" in body:
        raise ValueError("Layout expansion limit")
    result = []
    remaining = 60000
    for i, row in enumerate(rows):
        if isinstance(row, dict):
            fields = {f"{name}.{key}": v for key, v in row.items()}
        elif isinstance(row, list):
            fields = {f"{name}[{j}]": v for j, v in enumerate(row)}
        else:
            fields = {name: row}
        if index:
            fields[index] = i
        part = expand_row(body, fields)
        remaining -= len(part)
        if remaining < 0 or "<figure-ref" in part:
            raise ValueError("Unsupported repetition")
        result.append(part)
    return "".join(result)


def parse_figure_layout(source: str, *, charts: list | None = None) -> dict | None:
    """Return data for native components, without executing exported expressions."""
    figures = []
    binding = re.match(r"\{@body const points=(\[.{1,4096}\])\}\s*(?=<card)", source)
    if binding:
        source = source[binding.end() :]

    def replace_figure(match: re.Match) -> str:
        svg = bind_point_series(match[0], binding[1]) if binding else match[0]
        figure = static_figure(svg)
        dark = static_figure(svg, "#cbd5e1") if figure else None
        figures.append((figure, dark, (binding[0] if binding else "") + match[0]))
        return f'<figure-ref index="{len(figures) - 1}"/>'

    if len(source) > 60_000 or source.count("{#each") > 16 or source.count("<svg") > 16:
        return None
    if "<figure-ref" in source.lower() or "<!" in source or "<?" in source:
        return None
    try:
        if binding and source.count("<svg") != 1:
            return None
        source = SVG_BLOCK.sub(replace_figure, source)
        parser = _LayoutParser(figures, charts)
        # Discard the narrow saved action bindings. Their labels are rendered
        # as disabled controls, never as HTML or executable event attributes.
        source = re.sub(
            r'(<button\b[^<>\n]{0,200}?)\s+onClick=\{\(\)=>GenUI\.issueNewTurn\("(?:Done|Dismiss) (?:[\w-]{1,48}"|"\+\w+\.id)\)\}',
            r"\1",
            source,
        )
        source = re.sub(
            r'(<button\b[^<>\n]{0,200}?)\s+onClick=\{\(\)\s*=>\s*GenUI\.(?:openUrl|copy|issueNewTurn)\((?:"[^"<>\r\n]{1,1024}"|\w+\.\w+)\)\}',
            r"\1",
            source,
        )
        source = re.sub(r"\bpadding=\{\{left:([0-8])\}\}", r'indent="\1"', source)
        source = re.sub(
            r'\bradius=\{\{top(Left|Right):"md",bottom\1:"md"\}\}',
            lambda m: 'radius="' + m[1].lower() + '-md"',
            source,
        )
        source = source.replace('border={{size:1,color:"default"}}', "border")

        def range_values(m: re.Match) -> str:
            count = int(m[1])
            if not 1 <= count <= 128:
                raise ValueError("Layout range too long")
            return "{#each [" + ",".join(map(str, range(count))) + "] as "

        source = re.sub(
            r"\{#each Array\.from\(\{length:(\d{1,3})\},\(_,i\)=>i\) as ",
            range_values,
            source,
        )
        source = _EACH_LAYOUT.sub(_repeat, source)
        source = percentage_widths(source, {})
        # HTMLParser treats a slash after an unquoted value as part of the value.
        source = re.sub(r"(=\{(?:true|\d{1,3})\})/>", r"\1 />", source)
        source = re.sub(
            r'\bborder=\{\{size:([1-4]),color:"(#[0-9a-fA-F]{6})"\}\}',
            r'border="\1:\2"',
            source,
        )
        if len(source) > 60000 or re.search(r"\{(?![0-9]+\}|true\})", source):
            return None
        parser.feed(source)
        parser.close()
    except (ValueError, ArithmeticError, SyntaxError, RecursionError, AssertionError):
        return None
    if parser.stack or len(parser.roots) != 1 or parser.roots[0]["kind"] not in _ROOTS:
        return None
    return parser.roots[0]


class _LayoutParser(HTMLParser):
    def __init__(self, figures: list, charts: list | None = None):
        self.charts = charts or []
        super().__init__(convert_charrefs=False)
        self.figures = figures
        self.roots: list[dict] = []
        self.stack: list[dict] = []
        self.count = 0

    def handle_starttag(self, tag: str, attrs: list) -> None:
        if tag not in _TAGS or len(self.stack) >= 12 or self.count >= 400:
            raise ValueError("Unsupported layout")
        self.count += 1
        fields = dict(attrs)
        if len(fields) != len(attrs):
            raise ValueError("Duplicate attribute")
        if (
            tag in {"icon", "text"}
            and "inline" in fields
            and fields.pop("inline") not in (None, "{true}", "true")
        ):
            raise ValueError("Unsupported icon display")
        if tag == "button":
            if fields.pop("block", None) not in (None, "{true}"):
                raise ValueError("Invalid button width")
            if fields.pop("disabled", "{true}") not in (None, "{true}", "true"):
                raise ValueError("Unsupported button value")
            if fields.get("variant", "outline") not in {"outline", "ghost"}:
                raise ValueError("Unsupported button style")
        if fields.keys() - {
            "index",
            "indent",
            "minwidth",
            "theme",
            "query",
            "aspectratio",
            "variant",
            "name",
            "size",
            "align",
            "textalign",
            "radius",
            "color",
            "weight",
            "background",
            "border",
            "gap",
            "padding",
            "columns",
            "justify",
            "flex",
            "width",
            "height",
            "clip",
            "wrap",
            "direction",
            "tabularnums",
            "marker",
            "connector",
        }:
            raise ValueError("Unsupported attribute")
        for key, expected in {
            "tabularnums": "{true}",
            "clip": "{true}",
            "wrap": "wrap",
            "direction": "row",
        }.items():
            if key in {"clip", "tabularnums"} and fields.get(key) is None:
                continue
            if key in fields and fields[key] != expected:
                raise ValueError("Unsupported layout value")
        if tag == "list" and (
            fields.get("marker", "number") != "number"
            or fields.get("connector", "solid") != "solid"
        ):
            raise ValueError("Unsupported list style")
        if "theme" in fields and fields["theme"] not in {"light", "dark"}:
            raise ValueError("Unsupported colour scheme")
        if fields.get("justify", "start") not in {
            "start",
            "center",
            "end",
            "between",
        } or fields.get("flex", "1") not in {"1", "{1}"}:
            raise ValueError("Unsupported alignment")
        if tag == "chart-ref":
            index = fields.get("index") or ""
            if not index.isdigit() or int(index) >= len(self.charts):
                raise ValueError("Invalid chart")
            node = {"kind": "chart", "chart": self.charts[int(index)]}
        elif tag == "asyncimage":
            query = fields.get("query")
            if (
                not query
                or len(query) > 300
                or fields.keys() - {"query", "aspectratio"}
            ):
                raise ValueError("Invalid image request")
            node = {
                "kind": "image-request",
                "description": query,
                "source": self.get_starttag_text(),
            }
        elif tag == "figure-ref":
            index = fields.get("index", "")
            if not index.isdigit() or int(index) >= len(self.figures):
                raise ValueError("Invalid figure")
            figure, dark, source = self.figures[int(index)]
            fixed_width = re.match(r'<svg[^>]*\swidth="([0-9]{1,3}px)"', source)
            node = (
                {
                    "kind": "figure",
                    "image_url": figure.url,
                    "width": fixed_width[1] if fixed_width else None,
                    "dark_image_url": dark.url if dark else None,
                    "description": figure.description,
                    "spaced_url": figure.spaced_url,
                    "dark_spaced_url": dark.spaced_url if dark else None,
                    "source": source,
                }
                if figure
                else {
                    "kind": "unavailable",
                    "text": "Unsupported SVG geometry or expression",
                    "source": source,
                }
            )
        elif tag == "icon":
            if fields.get("name") not in {
                "layout-dashboard",
                "wallet",
                "link",
                "shopping-bag",
                "cpu",
                "accessibility",
                "arrow-right-circle",
                "bell",
                "calendar-clock",
                "car-front",
                "circle-help",
                "clapperboard",
                "cloud",
                "file-search",
                "flag",
                "folder-tree",
                "folders",
                "git-compare",
                "git-merge",
                "github",
                "library",
                "list-tree",
                "loader",
                "lock",
                "menu",
                "message-square-plus",
                "messages-square",
                "panel-right",
                "phone",
                "presentation",
                "receipt-text",
                "search",
                "search-check",
                "square",
                "workflow",
                "quote",
                "alarm-clock",
                "kanban",
                "shield",
                "heart-pulse",
                "briefcase",
                "file-badge",
                "handshake",
                "video",
                "terminal",
                "alert-triangle",
                "circle-dashed",
                "x",
                "check-circle",
                "check-circle-filled",
                "folder",
                "folder-open",
                "circle",
                "file-check",
                "arrow-down-up",
                "mail",
                "copy",
                "file-code",
                "shield-check",
                "clock",
                "file-spreadsheet",
                "alert-circle",
                "database",
                "package",
                "file-archive",
                "circle-dot",
                "scale",
                "archive",
                "clipboard-list",
                "download",
                "table",
                "chevron-right",
                "external-link",
                "bot",
                "files",
                "check",
                "folder-archive",
                "git-branch",
                "book-open",
                "landmark",
                "refresh-cw",
                "arrow-down",
                "arrow-up",
                "arrow-right",
                "layers",
                "settings",
                "clipboard-check",
                "trending-up",
                "users",
                "file-text",
                "globe",
                "message-square",
                "drafting-compass",
                "network",
                "image",
                "scan",
                "boxes",
                "file-chart-column",
            }:
                raise ValueError("Unsupported icon")
            node = {
                "kind": "icon",
                "icon": fields["name"],
                "size": fields.get("size"),
                "color": fields.get("color"),
            }
        else:

            def number(name: str, maximum: int) -> int | None:
                value = fields.get(name, "")
                match = re.fullmatch(r"(?:\{([0-9])\}|([0-9]))", value or "")
                if match and int(match[1] or match[2]) <= maximum:
                    return int(match[1] or match[2])
                if name in fields:
                    raise ValueError("Unsupported spacing")
                return None

            node = {
                "kind": "row"
                if tag == "box" and fields.get("direction") == "row"
                else tag,
                "children": [],
            }
            if "clip" in fields:
                node["clip"] = True
            if "wrap" in fields:
                node["wrap"] = True
            if "direction" in fields:
                node["gap"] = 0
            if "indent" in fields:
                if not re.fullmatch(r"[0-8]", fields["indent"] or ""):
                    raise ValueError("Invalid indentation")
                node["indent"] = int(fields["indent"])
            if re.fullmatch(r"(?:\{[0-9]\}|[0-9]{1,2}px)", fields.get("radius") or ""):
                node["radius"] = (
                    fields.pop("radius").strip("{}").removesuffix("px") + "px"
                )
            if "minwidth" in fields:
                if not re.fullmatch(r"\d{1,3}px", fields["minwidth"] or ""):
                    raise ValueError("Invalid width")
                node["min_width"] = fields["minwidth"]
            if tag == "button":
                node["variant"] = fields.get("variant", "outline")
            for key in ("theme", "justify"):
                if key in fields:
                    node[key] = fields[key]
            if fields.get("justify") == "center":
                node["center"] = True
            if "flex" in fields:
                node["flex"] = True
            for dim in ("width", "height", "size"):
                val = fields.get(dim) or ""
                if dim == "size" and tag != "box":
                    continue
                if re.fullmatch(r"\{[0-9]{1,3}\}", val):
                    val = val[1:-1] + "px"
                if re.fullmatch(
                    r"(?:[0-9]{1,3}px|(?:100(?:\.0{1,8})?|[0-9]{1,2}(?:\.\d{1,8})?)%)",
                    val,
                ):
                    if dim == "size":
                        node["width"] = node["height"] = val
                        del fields[dim]
                    else:
                        node[dim] = val
                elif dim in fields:
                    raise ValueError("Unsupported dimension")
            if re.fullmatch(
                r"#[a-fA-F0-9]{6}(?:[a-fA-F0-9]{2})?", fields.get("background") or ""
            ):
                node["background"] = fields.pop("background")
            if re.fullmatch(r"#[a-fA-F0-9]{6}", fields.get("color") or ""):
                node["color"] = fields.pop("color")
            rgba = re.fullmatch(
                r"rgba\((\d{1,3}),(\d{1,3}),(\d{1,3}),(0?\.\d{1,3}|1|0)\)",
                fields.get("background") or "",
            )
            if rgba and max(map(int, rgba.groups()[:3])) <= 255:
                node["background"] = (
                    "#"
                    + "".join(f"{int(v):02x}" for v in rgba.groups()[:3])
                    + f"{round(float(rgba[4]) * 255):02x}"
                )
                del fields["background"]
            if re.fullmatch(
                r"(?:[0-9]{1,2}px|0)(?: (?:[0-9]{1,2}px|0)){3}",
                fields.get("radius") or "",
            ):
                node["radius"] = fields.pop("radius")
            for name, allowed in {
                "align": {"start", "center", "end", "stretch", "baseline"},
                "textalign": {"start", "center", "end", "left", "right"},
                "radius": {"left-md", "right-md", "sm", "md", "lg", "xl", "full"},
                "color": {
                    "secondary",
                    "primary",
                    "prose",
                    "success",
                    "info",
                    "warning",
                    "danger",
                    "strong",
                    "subtle",
                    "tertiary",
                    "default",
                },
                "size": {"2xs", "xs", "sm", "md", "lg", "xl", "2xl", "3xl"},
                "weight": {"normal", "medium", "semibold", "bold"},
                "background": {
                    "transparent",
                    "surface",
                    "surface-secondary",
                    "surface-tertiary",
                },
            }.items():
                if name in fields:
                    if fields[name] not in allowed:
                        raise ValueError("Unsupported style")
                    node[name] = fields[name]
            if "border" in fields:
                stroke = re.fullmatch(
                    r"([1-4]):(#[a-fA-F0-9]{6})", fields["border"] or ""
                )
                if stroke:
                    node["border_width"] = int(stroke[1])
                    node["border_color"] = stroke[2]
                elif fields["border"] not in (None, "true"):
                    raise ValueError("Unsupported border")
                node["border"] = True
            for name in ("gap", "padding", "columns"):
                value = number(name, 4)
                if value is not None:
                    node[name] = value
        if self.stack:
            self.stack[-1].setdefault("children", []).append(node)
        else:
            self.roots.append(node)
        if tag not in _VOID:
            node["_tag"] = tag
            self.stack.append(node)

    def handle_startendtag(self, tag: str, attrs: list) -> None:
        if tag not in _VOID | {"box", "table-cell"}:
            raise ValueError("Unexpected self-closing tag")
        self.handle_starttag(tag, attrs)
        if tag in {"box", "table-cell"}:
            self.handle_endtag(tag)

    def handle_endtag(self, tag: str) -> None:
        if not self.stack or self.stack[-1].pop("_tag", None) != tag:
            raise ValueError("Unmatched layout tag")
        self.stack.pop()

    def handle_data(self, data: str) -> None:
        value = textwrap.dedent(data).strip()
        if value and self.stack:
            self.count += 1
            if self.count > 400 or "{" in value or "}" in value:
                raise ValueError("Invalid layout text")
            self.stack[-1]["children"].append({"kind": "markdown", "text": value})
        elif value:
            raise ValueError("Unexpected content")

    def handle_entityref(self, name: str) -> None:
        self.handle_data(f"&{name};")

    def handle_comment(self, data: str) -> None:
        raise ValueError("Unsupported comment")
