"""Native drawings for two saved statistical galleries. No application code runs."""

import hashlib
import json
import math
import re
import xml.etree.ElementTree as ET
from dataclasses import dataclass

from chatgpt_archive.static_figure import static_figure


@dataclass(frozen=True)
class Observation:
    """A value and its inspection area, relative to the SVG view box."""

    label: str
    value: str
    x: float
    y: float
    width: float
    height: float


@dataclass(frozen=True)
class Slide:
    label: str
    detail: str
    image_url: str
    dark_image_url: str
    observations: list[Observation]


@dataclass(frozen=True)
class Gallery:
    title: str
    reconstructed: bool
    slides: list[Slide]


# Only recognise the reviewed drawing templates. A change to the drawing logic
# must never silently produce a graph with different semantics. Names, captions
# and the numeric tables are decoded as data, never interpreted as JavaScript.
_HEADER = re.compile(
    r'<AppBlock title="([^"<>]{1,160})" app_block_id="(advanced-charts|statistical-explorer)"(?: variant="inline")?>'
)
_BRANCH = re.compile(r"(?:else )?if\(k===(\d+)(?:\|\|k===1)?\)\{")
_NUMBERS = re.compile(r"\[(?:-?\d{1,4},){1,11}-?\d{1,4}\]")
_TEMPLATES = {
    True: "c1e1cfaefd6d4f618075ec26262cac1985528b0813d77f128ef943f10054d86e",
    False: "5a9f9f60aa4130a80789f5c9a06c863362dc0b0a550b5092f73c132d760095c9",
}


def template_key(source: str) -> str:
    # Numeric data can vary within the fixed table dimensions.
    masked = _NUMBERS.sub(lambda m: "[" + str(m[0].count(",") + 1) + " values]", source)
    return hashlib.sha256(masked.encode()).hexdigest()


def parse_gallery(source: str) -> Gallery | None:
    if len(source) > 32768:
        return None
    raw = source.strip().replace("\r\n", "\n")
    header = _HEADER.match(raw)
    if not header or not raw.endswith("</AppBlock>"):
        return None
    full = header[2] == "advanced-charts"
    start = "const examples=" if full else "const names="
    try:
        offset = raw.index(start, header.end()) + len(start)
        items, end = json.JSONDecoder().raw_decode(raw[offset:])
        if not isinstance(items, list) or len(items) != 22:
            return None
        body = raw[offset + end :]
        if template_key(raw[header.end() : offset] + body) != _TEMPLATES[full]:
            return None
        palette = array(body)
        split = _BRANCH.split(body)
        blocks = dict(zip(map(int, split[1::2]), split[2::2], strict=True))
        slides = []
        for i, item in enumerate(items):
            if full and isinstance(item, list) and len(item) == 2:
                label, detail = item
            elif not full:
                label, detail = item, ""
            else:
                return None
            if (
                not isinstance(label, str)
                or not 1 <= len(label) <= 100
                or not isinstance(detail, str)
                or len(detail) > 500
            ):
                return None
            observations: list[Observation] = []
            svg = draw(i, blocks[0 if i == 1 else i], palette, full, observations)
            light = static_figure(svg)
            # Translucent heat-map cells composite over the card surface.
            dark_svg = svg.replace('fill="#112537"', 'fill="white"') if i == 7 else svg
            dark = static_figure(dark_svg, "#e2e8f0")
            if not light or not dark:
                return None
            slides.append(Slide(label, detail, light.url, dark.url, observations))
        return Gallery(header[1], full, slides)
    except (
        TypeError,
        KeyError,
        ValueError,
        IndexError,
        ArithmeticError,
        RecursionError,
    ):
        return None


def array(text: str, prefix: str = "") -> list:
    """Read one literal JSON array after a known delimiter."""
    i = text.index("[", text.index(prefix) + len(prefix))
    value, _ = json.JSONDecoder().raw_decode(text[i:])
    if not isinstance(value, list):
        raise TypeError("Expected array")
    return value


def _num(value: float) -> str:
    if not math.isfinite(value) or abs(value) > 10000:
        raise ValueError("Invalid gallery coordinate")
    return f"{value:.3f}".rstrip("0").rstrip(".")


class _Plot:
    """Draw on a fixed view box using the selected gallery's coordinate scale."""

    def __init__(self, colors: list[str], full: bool):
        self.root = ET.Element(
            "svg", viewBox=f"0 0 360 {235 if full else 215}", width="100%"
        )
        self.observations: list[Observation] = []
        self.full = full
        self.colors = colors
        self.left, self.base, self.unit = (42, 190, 1.56) if full else (35, 180, 1.4)
        self.faint = "#8b969e55" if full else "#89949b88"

    def observe(self, label, value, x, y, w, h):
        height = 235 if self.full else 215
        self.observations.append(
            Observation(
                str(label),
                str(value),
                round(x / 360, 5),
                round(y / height, 5),
                round(w / 360, 5),
                round(h / height, 5),
            )
        )

    def rect(self, x, y, w, h, c, r=2):
        if w < 0 or h < 0:
            raise ValueError("Negative dimensions")
        ET.SubElement(
            self.root,
            "rect",
            x=_num(x),
            y=_num(y),
            width=_num(w),
            height=_num(h),
            fill=c,
            rx=_num(r),
        )

    def line(self, x, y, x2, y2, c=None, w=1):
        ET.SubElement(
            self.root,
            "line",
            x1=_num(x),
            y1=_num(y),
            x2=_num(x2),
            y2=_num(y2),
            stroke=c or self.faint,
            strokeWidth=str(w),
        )

    def dot(self, x, y, r, c):
        ET.SubElement(self.root, "circle", cx=_num(x), cy=_num(y), r=_num(r), fill=c)

    def label(self, x, y, t, anchor="middle", size=11, c="currentColor"):
        ET.SubElement(
            self.root,
            "text",
            x=_num(x),
            y=_num(y),
            textAnchor=anchor,
            fontSize=str(size),
            fill=c,
        ).text = str(t)

    def path(self, d, fill="none", stroke="none", width=1):
        ET.SubElement(
            self.root, "path", d=d, fill=fill, stroke=stroke, strokeWidth=str(width)
        )

    def points(self, pairs):
        return "M" + " L".join(f"{_num(x)} {_num(y)}" for x, y in pairs)

    def legend(self, items):
        for i, name in enumerate(items):
            self.rect(54 + i * 105, 214, 10, 10, self.colors[i])
            self.label(69 + i * 105, 223, name, "start", 10)

    def grid(self, limit=100, suffix=""):
        for i in range(5):
            y = self.base - i * self.unit * 25
            self.line(self.left, y, 330 if self.full else 325, y)
            self.label(self.left - 6, y + 4, f"{limit * i / 4:g}{suffix}", "end", 10)
        if self.full:
            self.line(self.left, 20, self.left, self.base)
            self.line(self.left, self.base, 330, self.base)

    def stacked(self, block: str, normalized: bool = False) -> None:
        self.grid(suffix="%" if normalized else "")
        series = (
            array(block, "legend(")
            if self.full
            else ["Series 1", "Series 2", "Series 3"]
        )
        self.label(
            self.left, 17, "Share of group" if normalized else "Count", "start", 10
        )
        for i, row in enumerate(array(block)):
            x = (66 if self.full else 60) + i * 66
            y = self.base
            if any(v < 0 for v in row) or sum(row) <= 0:
                raise ValueError("Invalid stack")
            for j, v in enumerate(row):
                height = self.unit * v * (100 / sum(row) if normalized else 1)
                y -= height
                self.rect(x, y, 38 if self.full else 40, height, self.colors[j], 1)
                amount = f"{100 * v / sum(row):.1f}%" if normalized else str(v)
                self.observe(
                    f"Group {chr(65 + i)} · {series[j]}",
                    amount,
                    x + 19,
                    y + height / 2,
                    40,
                    height,
                )
                if height >= 19:
                    self.label(
                        x + 19,
                        y + height / 2 + 3,
                        amount,
                        size=9,
                        c="white" if j == 0 else "#132939",
                    )
            if not normalized:
                self.label(x + 19, y - 5, sum(row), size=10)
            self.label(x + 20, self.base + 16, "ABCDE"[i])
        if self.full:
            self.legend(series)
        else:
            for i, name in enumerate(series):
                self.rect(51 + 100 * i, 204, 7, 7, self.colors[i])
                self.label(62 + 100 * i, 211, name, "start", 9)

    def area(self, block: str) -> None:
        self.grid()
        if self.full:
            curve = [
                (48 + i * 46, self.base - self.unit * v)
                for i, v in enumerate(array(block))
            ]
            self.path(
                self.points([(48, self.base), *curve, (324, self.base)]) + " Z",
                self.colors[0] + "55",
            )
            self.path(self.points(curve), "none", self.colors[0], 2.4)
            for i, (x, y) in enumerate(curve):
                self.dot(x, y, 2.7, self.colors[0])
                self.observe(2020 + i, round((self.base - y) / self.unit), x, y, 42, 42)
                self.label(x, 207, 2020 + i, size=9)
        else:
            area, curve = re.findall(r'P\("(M[MLZ0-9 .]+)"', block)
            self.path(area, self.colors[0] + "66")
            self.path(curve, "none", self.colors[0], 2.5)

    def histogram(self, block: str) -> None:
        self.grid(40 if self.full else 100)
        for i, v in enumerate(array(block)):
            h = v * (3.9 if self.full else self.unit)
            x = 60.5 + i * 31 if self.full else 58.5 + i * 35
            self.observe(
                f"Score {i * 10}–{(i + 1) * 10}" if self.full else f"Interval {i + 1}",
                v,
                x,
                self.base - h / 2,
                30,
                h,
            )
            self.label(x, self.base - h - 5, v, size=10)
            self.rect(
                46 + i * 31 if self.full else 42 + i * 35,
                self.base - h,
                29 if self.full else 33,
                h,
                self.colors[0],
                0,
            )
        if self.full:
            for i in range(10):
                self.label(46 + 31 * i, 205, i * 10, size=9)
        self.label(
            180, 228 if self.full else 205, "Score" if self.full else "Value interval"
        )

    def box_plot(self, block: str) -> None:
        self.grid()
        for i, row in enumerate(array(block)):
            x = 92 + i * 92 if self.full else 86 + i * 104
            lo, q1, mid, q3, hi = [self.base - self.unit * v for v in row]
            self.observe(
                f"Group {chr(65 + i)}",
                f"Median {row[2]} · Quartiles {row[1]}–{row[3]} · Whiskers {row[0]}–{row[4]}",
                x,
                (lo + hi) / 2,
                55,
                lo - hi + 12,
            )
            self.line(x, lo, x, hi, "currentColor")
            for y in [lo, hi]:
                self.line(x - 11, y, x + 11, y, "currentColor")
            self.rect(x - 23, q3, 46, q1 - q3, self.colors[i])
            self.line(x - 23, mid, x + 23, mid, "white", 2)
            self.label(x, self.base + 16, "ABCDE"[i])
        if self.full:
            self.dot(92, 30, 3, self.colors[0])

    def violin(self, block: str) -> None:
        self.grid()

        # The first template contains an invalid unary-minus/exponent expression.
        # Use the intended Gaussian density instead of attempting to run it.
        def gaussian(v, mu, sd):
            return math.exp(-(((v - mu) / sd) ** 2))

        for i, mu in enumerate(array(block)):
            x = 96 + 88 * i if self.full else 90 + 92 * i
            centres = (
                ["42", "32, 70", "67"][i]
                if self.full
                else "25, 70"
                if i == 2
                else str(mu)
            )
            self.observe(
                f"Group {chr(65 + i)}", f"Density centres {centres}", x, 110, 60, 165
            )
            half = []
            for v in range(0, 101, 2):
                if self.full:
                    f = [
                        gaussian(v, 42, 18),
                        0.65 * gaussian(v, 32, 12) + gaussian(v, 70, 12),
                        gaussian(v, 67, 17),
                    ][i]
                else:
                    f = (
                        gaussian(v, mu, 17)
                        if i != 2
                        else 0.6 * gaussian(v, 25, 13) + gaussian(v, 70, 14)
                    )
                half.append(
                    (x + f * (27 if self.full else 26), self.base - self.unit * v)
                )
            self.path(
                self.points(half + [(2 * x - u, y) for u, y in reversed(half)]) + " Z",
                self.colors[i],
            )
            if self.full:
                y = self.base - [42, 56, 67][i] * self.unit
                self.line(x - 9, y, x + 9, y, "white", 2)
            self.label(x, self.base + 16, "ABCDE"[i])

    def waterfall(self, block: str) -> None:
        if self.full:
            self.grid(150)
        total = 0
        for i, (name, v) in enumerate(array(block)):
            start = 0 if i == 4 else total
            total = start + v
            x = 52 + i * 56 if self.full else 25 + i * 66
            scale = 1.04 if self.full else 1.2
            y = (190 if self.full else 170) - max(total, start) * scale
            w = 36 if self.full else 43
            self.observe(
                f"{i + 1}. {name}",
                f"{v:+} · Total {total}" if i in (1, 2, 3) else str(v),
                x + w / 2,
                y + abs(v) * scale / 2,
                w,
                max(14, abs(v) * scale),
            )
            self.rect(
                x,
                y,
                w,
                abs(v) * scale,
                self.colors[0]
                if i in (0, 4)
                else self.colors[2]
                if v > 0
                else self.colors[4],
            )
            self.label(
                x + w / 2, y - 5, f"+{v}" if v > 0 and i in (1, 2, 3) else v, size=10
            )
            self.label(x + w / 2, 205 if self.full else 190, name, size=10)
            if self.full and i < 4:
                self.line(x + w, 190 - total * scale, x + 56, 190 - total * scale)

    def heatmap(self, block: str) -> None:
        heat = (
            array(block)
            if self.full
            else [
                [(i * 37 + j * 21 + i * j * 11 + 16) % 90 + 10 for j in range(5)]
                for i in range(4)
            ]
        )
        columns = array(block, "});});") if self.full else list("ABCDE")
        for i, row in enumerate(heat):
            y = 38 + i * 35 if self.full else 35 + i * 37
            if self.full:
                self.label(48, y + 19, f"Group {i + 1}", "end", 9)
            for j, v in enumerate(row):
                x = 56 + j * 54 if self.full else 44 + j * 56
                self.rect(
                    x,
                    y,
                    51 if self.full else 53,
                    32 if self.full else 34,
                    self.colors[0]
                    + f"{round(255 * (0.1 + 0.009 * v if self.full else v / 100)):02x}",
                )
                self.observe(f"Group {i + 1} · {columns[j]}", v, x + 26, y + 16, 53, 34)
                self.label(
                    x + 26,
                    y + 20,
                    v,
                    c="white" if v > 80 else "#112537",
                )
        if self.full:
            for j, t in enumerate(columns):
                self.label(81 + j * 54, 27, t, size=10)
        self.label(180, 205, "Cell value: 0–100")

    def radar(self, block: str) -> None:

        def polar(i, r):
            angle = math.tau * i / 5
            return 180 + math.sin(angle) * r, (115 if self.full else 106) - math.cos(
                angle
            ) * r

        def polygon(values):
            return (
                self.points(
                    [
                        polar(i, v * (0.76 if self.full else 1))
                        for i, v in enumerate(values)
                    ]
                )
                + " Z"
            )

        for r in [25, 50, 75, 100] if self.full else [20, 40, 60, 80]:
            self.path(polygon([r] * 5), "none", self.faint)
        names = array(block, "p[i],2));") if self.full else "ABCDE"
        for j, t in enumerate(names):
            self.line(*polar(j, 0), *polar(j, 76 if self.full else 80))
            x, y = polar(j, 96)
            self.label(x, y + 4, t, size=10)
        if self.full:
            profiles = array(block, "q[1]));")
        else:
            profiles = [
                json.loads(s) for s in re.findall(r"P\(poly\((\[[0-9,]+\])\)", block)
            ]
        for j, name in enumerate(names):
            self.observe(
                name,
                f"Profile A {profiles[0][j]} · Profile B {profiles[1][j]}",
                *polar(j, 60),
                75,
                75,
            )
        for i, row in enumerate(profiles):
            self.path(polygon(row), self.colors[i] + "33", self.colors[i], 2)

    def treemap(self, block: str) -> None:
        for x, y, w, h, i, t in array(re.sub(r"p\[(\d)\]", r"\1", block)):
            self.observe(f"Area {chr(65 + i)}", t, x + w / 2, y + h / 2, w, h)
            self.rect(x, y, w, h, self.colors[i])
            self.label(
                x + w / 2,
                y + h / 2 + 4,
                t,
                size=11 if self.full else 13,
                c="#142533" if i in (1, 2) else "white",
            )
        if self.full:
            self.label(176, 210, "Proportional areas")

    def doughnut(self, block: str) -> None:
        y, radius = (104, 67) if self.full else (100, 62)
        theta = -math.pi / 2
        for i, v in enumerate(array(block)):
            x0, y0 = 180 + radius * math.cos(theta), y + radius * math.sin(theta)
            mid = theta + math.pi * v / 100
            name = array(block, "legend(")[i] if self.full else f"Segment {i + 1}"
            self.observe(
                name,
                f"{v}%",
                180 + radius * math.cos(mid),
                y + radius * math.sin(mid),
                86,
                86,
            )
            self.label(
                180 + (radius + 27) * math.cos(mid),
                y + (radius + 27) * math.sin(mid) + 4,
                f"{v}%",
                size=10,
            )
            theta += math.tau * v / 100
            x1, y1 = 180 + radius * math.cos(theta), y + radius * math.sin(theta)
            self.path(
                f"M{_num(x0)} {_num(y0)} A{radius} {radius} 0 {int(v > 50)} 1 {_num(x1)} {_num(y1)}",
                "none",
                self.colors[i],
                27 if self.full else 30,
            )
        self.label(180, 103, "100%", size=20 if self.full else 11)
        if self.full:
            self.label(180, 121, "Population", size=10)
            self.legend(array(block, "legend("))

    def funnel(self, block: str) -> None:
        for i, row in enumerate(array(block)):
            name, v = row if self.full else ("", row)
            w = v * (0.25 if self.full else 0.27)
            y = 20 + i * 35 if self.full else 17 + i * 34
            self.rect(180 - w / 2, y, w, 30, self.colors[i])
            self.observe(name or f"Stage {i + 1}", v, 180, y + 15, w, 30)
            self.label(180, y + 19, v, c="#142533" if i in (1, 2) else "white")
            if self.full:
                self.label(310, y + 19, name, "start", 9)

    def sankey(self, block: str) -> None:
        for shape, fill in re.findall(
            r'(?:path|P)\("(M[0-9 MCLZ]+)","(#[0-9a-f]+)"', block
        ):
            self.path(shape, fill)
        for x, y, w, h, i in re.findall(
            r"(?:rect|R)\((\d+),(\d+),(\d+),(\d+),[pc]\[(\d)\]\)", block
        ):
            self.rect(int(x), int(y), int(w), int(h), self.colors[int(i)])
        for x, y, t in re.findall(r'(?:tx|T)\((\d+),(\d+),"([^"]+)"\)', block):
            self.label(int(x), int(y), t, size=10)

    def forest(self, block: str) -> None:

        def effect(v):
            return 180 + 6.8 * v if self.full else 185 + 7 * v

        self.line(effect(0), 18, effect(0), 187, "currentColor")
        for i, row in enumerate(array(block)):
            value, lo, hi = map(effect, row[-3:])
            y = 30 + i * (35 if self.full else 33)
            self.label(
                6,
                y + 4,
                row[0] if self.full else "Pooled" if i == 4 else f"Study {i + 1}",
                "start",
                10,
            )
            self.observe(
                row[0] if self.full else "Pooled" if i == 4 else f"Study {i + 1}",
                f"{row[-3]} · Interval {row[-2]} to {row[-1]}",
                value,
                y,
                155,
                30,
            )
            self.line(lo, y, hi, y, self.colors[0], 2)
            if self.full:
                for x in (lo, hi):
                    self.line(x, y - 4, x, y + 4, self.colors[0])
            if self.full and i == 4:
                self.path(
                    self.points([(lo, y), (value, y - 7), (hi, y), (value, y + 7)])
                    + " Z",
                    self.colors[0],
                )
            else:
                self.rect(value - 4, y - 4, 8, 8, self.colors[0])
        for v in (-10, 0, 10, 20):
            self.label(effect(v), 210 if self.full else 202, v)
        if self.full:
            self.label(190, 227, "Effect (percentage points)")

    def dumbbell(self, block: str) -> None:
        for i, (u, v) in enumerate(array(block)):
            y = (35 if self.full else 30) + i * 33
            x1, x2 = [60 + n * 2.6 if self.full else 35 + n * 3 for n in (u, v)]
            self.label(35 if self.full else 20, y + 4, "ABCDE"[i])
            self.observe(
                chr(65 + i),
                f"Earlier {u} · Later {v} · Change {v - u:+}",
                (x1 + x2) / 2,
                y,
                x2 - x1 + 22,
                26,
            )
            self.line(x1, y, x2, y, self.faint, 4)
            self.dot(x1, y, 6, self.colors[1])
            self.dot(x2, y, 6, self.colors[0])
        if self.full:
            for i in range(6):
                self.label(60 + i * 52, 191, 20 * i, size=10)
            self.legend(["Later", "Earlier"])
        else:
            self.label(180, 205, "Earlier (amber) · Later (blue)")

    def slope(self, block: str) -> None:
        if self.full:
            for x in (93, 265):
                self.line(x, 25, x, 190)
        for i, (u, v) in enumerate(array(block)):
            y1, y2 = [self.base - n * (1.56 if self.full else 1.5) for n in (u, v)]
            for x, y in [(93, y1), (265, y2)]:
                self.observe(
                    f"Series {chr(65 + i)}",
                    f"Before {u} · After {v} · Change {v - u:+}",
                    x,
                    y,
                    50,
                    20,
                )
            self.line(93, y1, 265, y2, self.colors[i], 2)
            self.dot(93, y1, 3, self.colors[i])
            self.dot(265, y2, 3, self.colors[i])
            self.label(78, y1 + 4, u)
            self.label(281, y2 + 4, v)
        self.label(93, self.base + 17, "Before")
        self.label(265, self.base + 17, "After")

    def bubble(self, block: str) -> None:
        self.grid()
        for i, (x, y, v) in enumerate(array(block)):
            self.observe(
                f"Point {i + 1}",
                f"X {x} · Y {y} · Size {v}",
                self.left + x * (2.88 if self.full else 2.9),
                self.base - y * self.unit,
                36,
                36,
            )
            self.dot(
                self.left + x * (2.88 if self.full else 2.9),
                self.base - y * self.unit,
                math.sqrt(v) * (3.8 if self.full else 3.6),
                self.colors[i % 5] + "bb",
            )
        self.label(
            180,
            self.base + 25,
            "X variable · bubble area = population"
            if self.full
            else "Size encodes third variable",
        )

    def lollipop(self, block: str) -> None:
        for i, v in enumerate(array(block)):
            y = 35 + i * 34 if self.full else 30 + i * 33
            x = 60 + v * 3.2 if self.full else 40 + v * 3.6
            self.label(40 if self.full else 20, y + 4, "ABCDE"[i])
            self.line(60 if self.full else 40, y, x, y, self.colors[0], 2)
            self.observe(chr(65 + i), v, x, y, 36, 28)
            self.dot(x, y, 6, self.colors[0])
            self.label(x + 12, y + 4, v, "start")
        if self.full:
            for i in range(5):
                self.label(60 + i * 64, 209, i * 20, size=10)

    def bullet(self, block: str) -> None:
        for i, (v, target) in enumerate(array(block)):
            y = 40 + i * 58 if self.full else 38 + i * 56
            self.label(12, y - 8, f"Group {i + 1}", "start", 10)
            for x, w, fill in [
                (12, 150, self.faint),
                (162, 90, self.colors[1] + "45"),
                (252, 96, self.colors[2] + "55"),
            ]:
                self.rect(x, y, w, 20, fill)
            self.observe(
                f"Group {i + 1}",
                f"Result {v} · Target {target} · Gap {v - target:+}",
                180,
                y + 10,
                336,
                32,
            )
            self.label(348, y - 8, f"{v} / {target}", "end", 10)
            self.rect(12, y + 7, v * 3.36, 7, self.colors[0])
            self.line(
                12 + target * 3.36, y - 3, 12 + target * 3.36, y + 23, "currentColor", 2
            )
        if self.full:
            self.label(12, 218, 0, "start")
            self.label(348, 218, 100, "end")
        else:
            self.label(180, 204, "Bar = result · Marker = target")

    def multiples(self, block: str) -> None:
        for i, row in enumerate(array(block)):
            x = 8 + i % 2 * 175
            y = 12 + i // 2 * 108 if self.full else 5 + i // 2 * 100
            self.label(x + 80, y + 12, "Group " + "ABCDE"[i])
            for j, v in enumerate(row):
                self.observe(
                    f"Group {chr(65 + i)} · Point {j + 1}",
                    v,
                    x + 15 + j * 35,
                    y + 89 - v * 0.68,
                    29,
                    32,
                )
            for v in (0, 50, 100):
                self.line(x + 13, y + 89 - v * 0.68, x + 158, y + 89 - v * 0.68)
            self.path(
                self.points(
                    [(x + 15 + j * 35, y + 89 - v * 0.68) for j, v in enumerate(row)]
                ),
                "none",
                self.colors[i],
                2.5,
            )

    def pareto(self, block: str) -> None:
        if self.full:
            self.grid(50)
        cumulative = []
        total = 0
        for i, v in enumerate(array(block, "" if self.full else "q=[];")):
            x = 57 + i * 54 if self.full else 44 + i * 56
            h = v * (3.12 if self.full else 3)
            self.rect(x, self.base - h, 34 if self.full else 35, h, self.colors[0])
            self.label(x + 17, self.base + 15, "ABCDE"[i])
            total += v
            self.observe(
                chr(65 + i),
                f"Frequency {v} · Cumulative {total}%",
                x + 17,
                self.base - h / 2,
                44,
                h + 12,
            )
            cumulative.append(
                (x + 17, self.base - total * (1.56 if self.full else 1.5))
            )
        self.path(self.points(cumulative), "none", self.colors[1], 2.5)
        for x, y in cumulative:
            self.dot(x, y, 3, self.colors[1])
        if self.full:
            self.label(330, 29, "100%", "end", 10)
            self.label(330, 107, "50%", "end", 10)
            self.legend(["Frequency", "Cumulative"])

    def calendar(self, block: str) -> None:
        shades = array(block)
        for week in range(12):
            for day in range(7):
                value = (week * 17 + day * 13 + day * week * 7) % 5
                self.observe(
                    f"Week {week + 1} · Day {day + 1}",
                    f"Intensity {value + 1} of 5",
                    (46.5 if self.full else 43.5) + week * 25,
                    (41.5 if self.full else 31.5) + day * 23,
                    20,
                    20,
                )
                self.rect(
                    (37 if self.full else 34) + week * 25,
                    (32 if self.full else 22) + day * 23,
                    19,
                    19,
                    shades[value],
                    3,
                )
        if self.full:
            for i, name in enumerate(["Mon", "Wed", "Fri", "Sun"]):
                self.label(31, 45 + i * 46, name, "end", 9)
            for i in range(4):
                self.label(49 + i * 75, 20, "W" + str(i * 3 + 1), size=9)
            self.label(130, 218, "Low", "end", 10)
            self.label(230, 218, "High", "start", 10)
            for i, shade in enumerate(shades):
                self.rect(135 + i * 18, 207, 14, 14, shade)
        else:
            self.label(180, 201, "12 weeks of activity")


def draw(
    index: int,
    block: str,
    colors: list[str],
    full: bool,
    observations: list[Observation] | None = None,
) -> str:
    """The saved selector order is part of the two reviewed templates."""
    plot = _Plot(colors, full)
    if index in (0, 1):
        plot.stacked(block, normalized=index == 1)
    else:
        renderers = (
            plot.area,
            plot.histogram,
            plot.box_plot,
            plot.violin,
            plot.waterfall,
            plot.heatmap,
            plot.radar,
            plot.treemap,
            plot.doughnut,
            plot.funnel,
            plot.sankey,
            plot.forest,
            plot.dumbbell,
            plot.slope,
            plot.bubble,
            plot.lollipop,
            plot.bullet,
            plot.multiples,
            plot.pareto,
            plot.calendar,
        )
        if not 2 <= index < len(renderers) + 2:
            raise ValueError("Unrecognised gallery selection")
        renderers[index - 2](block)
    if observations is not None:
        observations.extend(plot.observations)
    return ET.tostring(plot.root, encoding="unicode")
