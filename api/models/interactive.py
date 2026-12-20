"""Decode saved widgets as bounded data. Never evaluate a binding or callback."""

import json
import re
from typing import Literal

from pydantic import BaseModel


class ScenarioSegment(BaseModel):
    kind: Literal["scenario"] = "scenario"
    title: str
    assumption: str
    caption: str
    initial: int
    step: int
    baseline: int
    gain: int
    source: str


class Place(BaseModel):
    name: str
    address: str


class LocationsSegment(BaseModel):
    kind: Literal["locations"] = "locations"
    title: str
    points: list[Place]
    source: str


_MAP = re.compile(
    r'<MapWidgetV3 title="([^"<>]{1,200})" points=\{(\[.*\])\}'
    r'(?: carousel=\{\{"visibility":"hidden"\}\})?\s*/>'
)


def parse_locations(source: str) -> LocationsSegment | None:
    if len(source) > 32768 or not (match := _MAP.fullmatch(source.strip())):
        return None
    try:
        rows = json.loads(match[2])
    except (ValueError, RecursionError):
        return None
    if not isinstance(rows, list) or not 1 <= len(rows) <= 100:
        return None
    points = []
    for row in rows:
        if not isinstance(row, dict) or not all(
            isinstance(row.get(key), str) and 0 < len(row[key]) <= 500
            for key in ("name", "address")
        ):
            return None
        points.append(Place(name=row["name"], address=row["address"]))
    return LocationsSegment(title=match[1], points=points, source=source)


_STATE = re.compile(
    r"\{@body const \[coverage,setCoverage\]=DIL\.useState\((\d{1,3})\)\}\s*"
    r"\{@body const outcomes=(\d{1,4})\+(\d{1,2})\*coverage\}\s*"
    r"<card gap=\{4\}>\s*<title>([^<>{}]{1,200})</title>"
)
_SLIDER = re.compile(
    r"<slider min=\{0\} max=\{100\} step=\{(\d{1,3})\} value=\{coverage\} "
    r'onChange=\{setCoverage\} marks=\{\[\{value:0,label:"0%"\},'
    r'\{value:50,label:"50%"\},\{value:100,label:"100%"\}\]\}/>'
)


def parse_scenario(source: str) -> ScenarioSegment | None:
    """Support linear coverage models for a population of 1,000 with a 0–100 slider."""
    if len(source) > 12000 or not (state := _STATE.match(source)):
        return None
    slider = _SLIDER.search(source)
    if not slider or source.count("<slider") != 1 or source.count("{@body") != 2:
        return None
    initial, baseline, gain, step = map(int, (*state.groups()[:3], slider[1]))
    if not step or 100 % step or initial > 100 or initial % step or baseline + gain * 100 > 1000:
        return None
    captions = re.findall(r"<caption>([^<>{}]{1,600})</caption>", source)
    if len(captions) != 5 or not source.endswith("</card>"):
        return None
    # Reject additional expressions, tags or events, even though none are executed.
    body = source[state.end() :].replace(slider[0], "")
    if re.search(
        r"<(?!/?(?:caption|row|text|spacer|title|divider|grid|grid-item|svg|g|rect|box|card)(?=[\s/>]))|\bon\w+\s*=",
        body,
        re.I,
    ):
        return None
    expressions = re.findall(r"\{([^{}]*)\}", body)
    if expressions != [
        "true",
        "coverage",
        "2",
        "true",
        "coverage*10",
        "true",
        "outcomes",
        "outcomes*.3",
        "17+outcomes*.3",
        "outcomes",
        "3",
        f"outcomes-{baseline}",
    ]:
        return None
    return ScenarioSegment(
        title=state[4],
        assumption=captions[0],
        caption=captions[-1],
        initial=initial,
        step=step,
        baseline=baseline,
        gain=gain,
        source=source,
    )


class ChecklistItem(BaseModel):
    id: str
    label: str
    selection: Literal["Done", "Dismiss"] | None = None


class ChecklistSegment(BaseModel):
    """An archived checklist. Bindings survive only in the inert source disclosure."""

    kind: Literal["checklist"] = "checklist"
    title: str
    caption: str
    items: list[ChecklistItem]
    source: str
    selection_source: Literal["saved", "reply", "none"] = "none"

    def restore(self, metadata: dict, replies: list[str]) -> None:
        view = metadata.get("view_state")
        root = view.get("root") if isinstance(view, dict) else None
        states = root.get("states") if isinstance(root, dict) else None
        if isinstance(states, dict):
            self.selection_source = "saved"
        elif len(replies) == 1:
            # Some earlier imports lack view_state. Accept only an explicit,
            # unambiguous reply to this exact message and only known item IDs.
            states = {}
            ids = {item.id for item in self.items}
            for group in replies[0].split("; "):
                verb, _, raw = group.partition(" ")
                if verb not in ("Done", "Dismiss") or len(raw) > 2048:
                    return
                for key in raw.split(", "):
                    if key not in ids or key in states:
                        return
                    states[key] = verb
            self.selection_source = "reply"
        else:
            return
        for item in self.items:
            value = states.get(item.id)
            if value in ("Done", "Dismiss"):
                item.selection = value


def parse_checklist(source: str) -> ChecklistSegment | None:
    """Read literal rows and fixed two-choice controls without evaluating expressions."""
    prefix = "{@body const items="
    if len(source) > 16000 or not source.startswith(prefix):
        return None
    try:
        items, end = json.JSONDecoder().raw_decode(source[len(prefix) :])
    except (ValueError, RecursionError):
        return None
    if not isinstance(items, list) or not 1 <= len(items) <= 100:
        return None
    rest = source[len(prefix) + end :]
    if not rest.startswith("}") or not rest.endswith("</card>"):
        return None
    if any(
        x not in rest
        for x in (
            "DIL.useState({})",
            "{#each items as item}",
            "{item[1]}",
            "{item[0]}",
            '<checkbox checked={states[item[0]]==="Done"}',
            '<checkbox checked={states[item[0]]==="Dismiss"}',
            "GenUI.issueNewTurn(",
            "Submit changes",
        )
    ):
        return None
    if rest.count("<checkbox ") != 2 or re.search(
        r"<(?!/?(?:card|row|caption|text|title|table|table-cell|table-row|button|spacer|checkbox)(?=[\s/>]))",
        rest,
    ):
        return None
    title = re.search(r'<title(?: size="\w+")?>([^<>{}]{1,160})</title>', rest)
    caption = re.search(r"<caption>([^<>{}]{1,300})</caption>", rest)
    if not title or not caption:
        return None
    rows = []
    seen = set()
    for item in items:
        if (
            not isinstance(item, list)
            or len(item) != 2
            or not all(isinstance(v, str) for v in item)
        ):
            return None
        key, label = item
        if key in seen or not re.fullmatch(r"[\w-]{1,48}", key) or not 1 <= len(label) <= 400:
            return None
        seen.add(key)
        rows.append(ChecklistItem(id=key, label=label))
    return ChecklistSegment(title=title[1], caption=caption[1], items=rows, source=source)


class UsageRow(BaseModel):
    period: str
    model: str
    level: str
    responses: int
    tokens: int
    color: str


class UsageSegment(BaseModel):
    kind: Literal["usage-filter"] = "usage-filter"
    title: str
    options: dict[str, str]
    rows: list[UsageRow]
    maximum: int
    source: str


def parse_usage_filter(source: str) -> UsageSegment | None:
    """Recognise a local thinking-level filter over a literal five-column table."""
    prefix = "{@body const rows="
    if not source.startswith(prefix) or len(source) > 16000:
        return None
    try:
        rows, end = json.JSONDecoder().raw_decode(source[len(prefix) :])
        body = source[len(prefix) + end :]
        if not isinstance(rows, list) or not 1 <= len(rows) <= 100:
            return None
        if any(
            s not in body
            for s in (
                'DIL.useState("All")',
                'rows.filter(r=>level==="All"||r[2]===level)',
                "{#each filtered as r,i}",
                "(r[4]/1000000).toFixed(3)",
                "filtered.reduce((s,r)=>s+r[4],0)",
                "filtered.reduce((s,r)=>s+r[3],0)",
            )
        ):
            return None
        options_match = re.search(r"options=\{(\[.*?\])\}", body)
        title = re.search(r'<text size="sm">([^<>{}]{1,160})</text>', body)
        scale = re.search(r"r\[4\]/(\d{1,15})\*100", body)
        paint = re.search(
            r'background=\{r\[1\]==="([\w.-]+)"\?"(#[0-9a-fA-F]{6})":'
            r'r\[2\]==="([\w ]+)"\?"(#[0-9a-fA-F]{6})":"(#[0-9a-fA-F]{6})"\}',
            body,
        )
        if not (options_match and title and scale and paint):
            return None
        maximum = int(scale[1])
        entries = json.loads(options_match[1])
        if not isinstance(entries, list) or not 1 <= len(entries) <= 16 or not maximum:
            return None
        options = {}
        for option in entries:
            if not isinstance(option, dict) or not all(
                isinstance(option.get(k), str) and 0 < len(option[k]) <= 64
                for k in ("label", "value")
            ):
                return None
            options[option["value"]] = option["label"]
        if "All" not in options:
            return None
        parsed = []
        for row in rows:
            if not isinstance(row, list) or len(row) != 5:
                return None
            period, model, level, count, tokens = row
            if (
                not all(isinstance(v, str) and 0 < len(v) <= 100 for v in row[:3])
                or level not in options
            ):
                return None
            if not all(type(v) is int and 0 <= v <= 10**12 for v in row[3:]) or tokens > maximum:
                return None
            color = paint[2] if model == paint[1] else paint[4] if level == paint[3] else paint[5]
            parsed.append(
                UsageRow(
                    period=period,
                    model=model,
                    level=level,
                    responses=count,
                    tokens=tokens,
                    color=color,
                )
            )
        return UsageSegment(
            title=title[1], options=options, rows=parsed, maximum=maximum, source=source
        )
    except (ValueError, RecursionError):
        return None
