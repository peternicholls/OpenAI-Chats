"""Optional display variants for recurring conceptual SVG layouts.

Match the actual geometry, never conversation IDs or English label strings.
Only called on the already allowlisted tree, after saving the original render.
"""

import math
import re
import xml.etree.ElementTree as ET


def _positions(nodes: list[ET.Element], keys: str) -> list[tuple[str, ...]]:
    return [tuple(node.get(k, "") for k in keys.split()) for node in nodes]


def _network_spacing(root: ET.Element) -> bool:
    """Shorten straight centre-to-centre links in labelled circle networks."""
    circles = root.findall("circle")
    labels = root.findall("text")
    paths = root.findall("g/path")
    if not 2 <= len(circles) == len(labels) or len(paths) != 1:
        return False
    path = paths[0]
    commands = path.get("d", "")
    if not re.fullmatch(r"(?:[ML]\d+ +\d+ *)+", commands) or len(commands) > 4096:
        return False
    if path.get("marker-end") or path.get("fill", "none") != "none":
        return False
    nodes = {}
    for circle, label in zip(circles, labels, strict=True):
        params = [circle.get(k, "") for k in ("cx", "cy", "r")] + [
            label.get(k, "") for k in ("x", "y")
        ]
        if not all(re.fullmatch(r"\d{1,4}", v) for v in params):
            return False
        x, y, r, tx, ty = map(int, params)
        if (
            x != tx
            or abs(y - ty) > r / 2
            or label.get("text-anchor") != "middle"
            or not r
        ):
            return False
        nodes[(x, y)] = r
    segments = []
    prev = None
    for op, sx, sy in re.findall(r"([ML])(\d+) +(\d+)", commands):
        end = (int(sx), int(sy))
        if end not in nodes:
            return False
        if op == "L":
            if not prev:
                return False
            length = math.dist(prev, end)
            if length <= nodes[prev] + nodes[end]:
                return False
            ux, uy = (end[0] - prev[0]) / length, (end[1] - prev[1]) / length
            segments.append(
                f"M{prev[0] + ux * nodes[prev]:.3f} {prev[1] + uy * nodes[prev]:.3f} "
                f"L{end[0] - ux * nodes[end]:.3f} {end[1] - uy * nodes[end]:.3f}"
            )
        prev = end
    if not segments:
        return False
    path.set("d", " ".join(segments))
    x, y, w, h = map(float, re.split(r"[\s,]+", root.get("viewBox", "").strip()))
    left = min(x, *(cx - r - 2 for (cx, _), r in nodes.items()))
    top = min(y, *(cy - r - 2 for (_, cy), r in nodes.items()))
    right = max(x + w, *(cx + r + 2 for (cx, _), r in nodes.items()))
    bottom = max(y + h, *(cy + r + 2 for (_, cy), r in nodes.items()))
    root.set("viewBox", f"{left:g} {top:g} {right - left:g} {bottom - top:g}")
    return True


def improve_spacing(root: ET.Element) -> bool:
    if any("transform" in n.attrib for n in root.iter()):
        return False
    labels = root.findall("g/text")
    bounds = root.get("viewBox")
    if _network_spacing(root):
        return True
    if bounds == "0 0 340 228":
        circles = root.findall("circle")
        if _positions(circles, "cx cy r") != [
            ("115", "86", "73"),
            ("225", "86", "73"),
            ("170", "151", "73"),
        ] or _positions(labels, "x y") != [
            ("103", "70"),
            ("103", "85"),
            ("237", "70"),
            ("237", "85"),
            ("170", "181"),
            ("170", "112"),
            ("170", "126"),
        ]:
            return False
        # Equal radii, wider three-way overlap. Move each label into its own region.
        circles[0].set("cx", "134")
        circles[1].set("cx", "206")
        for label, (x, y) in zip(
            labels,
            [
                (100, 61),
                (100, 76),
                (240, 61),
                (240, 76),
                (170, 181),
                (170, 98),
                (170, 112),
            ],
            strict=True,
        ):
            label.attrib.update(x=str(x), y=str(y))
        return True

    if bounds == "0 0 340 260":
        if _positions(root.findall("ellipse"), "cx cy rx ry") != [
            ("170", "133", "163", "122"),
            ("170", "146", "130", "94"),
            ("170", "158", "95", "68"),
            ("170", "171", "53", "40"),
        ] or _positions(labels, "x y") != [
            ("170", "36"),
            ("170", "75"),
            ("170", "113"),
            ("170", "175"),
        ]:
            return False
        # A square viewport keeps all four boundaries circular when the image scales.
        root.set("viewBox", "0 0 340 340")
        for ring, radius in zip(
            root.findall("ellipse"), (162, 123, 84, 41), strict=True
        ):
            ring.tag = "circle"
            del ring.attrib["rx"], ring.attrib["ry"]
            ring.attrib.update(cx="170", cy="170", r=str(radius))
        for label, y in zip(labels, (32, 71, 112, 175), strict=True):
            label.set("y", str(y))
            text = label.text or ""
            if y not in (71, 112) or len(text) <= 13 or " " not in text:
                continue
            # Wrap around the midpoint to keep long labels inside the narrow rings.
            split = min(
                (i for i, c in enumerate(text) if c == " "),
                key=lambda i: abs(i - len(text) / 2),
            )
            label.text = None
            label.set("font-size", "11")
            for line, baseline in [(text[:split], y - 6), (text[split + 1 :], y + 7)]:
                ET.SubElement(label, "tspan", x="170", y=str(baseline)).text = line
        return True

    if bounds == "0 0 340 270":
        paths = root.findall("g[@marker-end]/path")
        if _positions(root.findall("g/rect"), "x y width height") != [
            ("105", "18", "130", "46"),
            ("215", "106", "120", "48"),
            ("105", "196", "130", "46"),
            ("5", "106", "120", "48"),
        ] or [p.get("d") for p in paths] != [
            "M210 44 Q275 44 275 104",
            "M275 155 Q275 218 210 218",
            "M130 218 Q65 218 65 155",
            "M65 104 Q65 44 130 44",
        ]:
            return False
        # Terminate at the rectangle edges with two units of clearance for the tips.
        for path, d in zip(
            paths,
            [
                "M237 41 Q275 41 275 104",
                "M275 156 Q275 219 237 219",
                "M103 219 Q65 219 65 156",
                "M65 104 Q65 41 103 41",
            ],
            strict=True,
        ):
            path.set("d", d)
        return True
    return False
