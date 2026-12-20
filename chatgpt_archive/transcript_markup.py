"""Recognize bounded custom declarations in exported Markdown."""

import json
import re
from collections.abc import Iterator
from dataclasses import dataclass

from chatgpt_archive.markdown_source import code_spans

MAX_CHART_LENGTH = 32_768

_APP = re.compile(r"(?m)^ {0,3}<AppBlock\b")
_APP_END = re.compile(r"(?m)^[ \t]*</AppBlock>[ \t]*(?=\r?$)")
_INLINE_APP_END = re.compile(r"</AppBlock>[ \t]*(?=\r?$)")
_CHART = re.compile(r"(?m)^ {0,3}<Chart\b")
_WRITING = re.compile(r"\\?<WritingBlock\b[^<>\r\n]{0,240}>")
_WRITING_END = re.compile(r"\\?</WritingBlock\s*>")
_CHART_PREFIX = re.compile(r" {0,3}<Chart content=\{\s*(?=\{)")
_CHART_END = re.compile(r"\s*\}\s*/>[ \t]*(?=\r?$)", re.MULTILINE)


@dataclass(frozen=True)
class Markup:
    kind: str
    start: int
    end: int
    text: str


def _chart_end(text: str, start: int, first_line_end: int) -> int:
    # Bound the scan even when an opening is missing its closing delimiter.
    limit = min(len(text), start + MAX_CHART_LENGTH)
    prefix = _CHART_PREFIX.match(text, start, limit)
    if prefix is None:
        return first_line_end
    body = text[prefix.end() : limit]
    try:
        _, offset = json.JSONDecoder().raw_decode(body)
    except (ValueError, RecursionError):
        return first_line_end
    suffix = _CHART_END.match(text, prefix.end() + offset, limit)
    return suffix.end() if suffix else first_line_end


def literal_blocks(text: str) -> Iterator[Markup]:
    """Find supported declarations outside Markdown code."""
    candidates = sorted(
        [(m.start(), m.end(), "app") for m in _APP.finditer(text)]
        + [(m.start(), m.end(), "chart") for m in _CHART.finditer(text)]
        + [(m.start(), m.end(), "writing") for m in _WRITING.finditer(text)]
    )
    protected = iter(code_spans(text))
    code = next(protected, None)
    previous_end = 0
    for start, opening_end, kind in candidates:
        if start < previous_end:
            continue
        while code and (code[1] <= start or code[0] < previous_end):
            code = next(protected, None)
        if code and code[0] <= opening_end - 1 < code[1]:
            continue
        newline = text.find("\n", opening_end)
        end = len(text) if newline < 0 else newline
        if kind == "writing":
            close = _WRITING_END.search(text, opening_end, min(len(text), start + 60_000))
            if not close:
                continue
            end = close.end()
        elif kind == "app":
            close = _INLINE_APP_END.search(text, opening_end, end) or _APP_END.search(
                text, opening_end
            )
            if close:
                end = close.end()
            else:
                # Keep the entire body inert when an application is unterminated.
                end = len(text)
        else:
            end = _chart_end(text, start, end)
        previous_end = end
        yield Markup(kind, start, end, text[start:end])


def writing_content(source: str) -> str | None:
    """Extract the draft without interpreting its contents as executable markup."""
    opening = _WRITING.match(source)
    if not opening:
        return None
    closing = _WRITING_END.search(source, opening.end())
    if not closing:
        return None
    return source[opening.end() : closing.start()].strip("\r\n")
