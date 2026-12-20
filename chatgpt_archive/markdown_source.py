"""Locate Markdown code without modifying the original source offsets."""

import re
from collections import defaultdict
from collections.abc import Iterator

_FENCE = re.compile(r"^[\t >]*(?:[-+*]|\d+[.)])?[\t >]*(`{3,}|~{3,})([^\r\n]*)$")
_TICKS = re.compile(r"`+")
_BLANK = re.compile(r"\r?\n[\t >]*\r?\n")


def _inline_spans(text: str, offset: int) -> Iterator[tuple[int, int]]:
    for block in _inline_blocks(text):
        start, end = block
        runs = list(_TICKS.finditer(text, start, end))
        next_run = {}
        closes = defaultdict(list)
        for i in range(len(runs) - 1, -1, -1):
            size = len(runs[i][0])
            if closes[size]:
                next_run[i] = closes[size][-1]
            closes[size].append(i)
        i = 0
        while i < len(runs):
            tick = runs[i]
            backslashes = 0
            while (
                tick.start() - backslashes > start and text[tick.start() - backslashes - 1] == "\\"
            ):
                backslashes += 1
            close = next_run.get(i)
            if close is not None and backslashes % 2 == 0:
                yield offset + tick.start(), offset + runs[close].end()
                i = close
            i += 1


def _inline_blocks(text: str) -> Iterator[tuple[int, int]]:
    start = 0
    for boundary in _BLANK.finditer(text):
        yield start, boundary.start()
        start = boundary.end()
    yield start, len(text)


def code_spans(text: str) -> Iterator[tuple[int, int]]:
    """Yield ordered fence and inline code ranges, including delimiters."""
    fence = ""
    start = prose_start = offset = 0
    for line in text.splitlines(keepends=True):
        match = _FENCE.fullmatch(line.rstrip("\r\n"))
        end = offset + len(line)
        if match:
            ticks, info = match.groups()
            if fence:
                if ticks[0] == fence[0] and len(ticks) >= len(fence) and not info.strip():
                    yield start, end
                    fence = ""
                    prose_start = end
            elif ticks[0] == "~" or "`" not in info:
                yield from _inline_spans(text[prose_start:offset], prose_start)
                fence, start = ticks, offset
        offset = end
    if fence:
        yield start, len(text)
    else:
        yield from _inline_spans(text[prose_start:], prose_start)
