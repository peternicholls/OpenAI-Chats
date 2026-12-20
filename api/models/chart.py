"""Validate the literal data in saved Chart declarations."""

import json
import re
from typing import Annotated, Literal

from pydantic import BaseModel, ConfigDict, Field, FiniteFloat, model_validator
from pydantic.alias_generators import to_camel

from chatgpt_archive.transcript_markup import MAX_CHART_LENGTH

Label = Annotated[str, Field(max_length=160)]
Key = Annotated[str, Field(min_length=1, max_length=80)]


class ChartFields(BaseModel):
    model_config = ConfigDict(extra="forbid", strict=True, alias_generator=to_camel)


class ChartBand(ChartFields):
    lower_key: Key
    upper_key: Key


class ChartSeries(ChartFields):
    data_key: Key
    label: Label | None = None
    value_suffix: Label | None = None
    value_format: Literal["compact"] | None = None
    band: ChartBand | None = None


class ChartData(ChartFields):
    chart_type: Literal["bar", "line", "scatter", "pie"]
    x_key: Key | None = None
    name_key: Key | None = None
    value_key: Key | None = None
    layout: Literal["vertical"] | None = None
    x_axis_scale: Literal["linear"] | None = None
    x_axis_label: Label | None = None
    y_axis_label: Label | None = None
    y_axis_min: FiniteFloat | None = None
    y_axis_max: FiniteFloat | None = None
    series: Annotated[list[ChartSeries], Field(min_length=1, max_length=8)]
    data: Annotated[list[dict[Key, Label | FiniteFloat]], Field(min_length=1, max_length=200)]

    @model_validator(mode="after")
    def validate_values(self) -> "ChartData":
        pie = self.chart_type == "pie"
        category = self.name_key if pie else self.x_key
        if category is None or (pie and (self.x_key or self.layout)):
            raise ValueError("Invalid category")
        if not pie and (self.name_key or self.value_key):
            raise ValueError("Pie keys are only allowed on pie charts")
        if self.x_axis_scale and (
            self.chart_type not in {"line", "scatter"}
            or any(type(row.get(category)) is not float for row in self.data)
        ):
            raise ValueError("Linear charts need numeric x coordinates")
        if self.layout and self.chart_type != "bar":
            raise ValueError("Horizontal layout requires bars")
        if pie and (len(self.series) != 1 or self.value_key != self.series[0].data_key):
            raise ValueError("Pie requires one value series")
        if (
            self.y_axis_min is not None
            and self.y_axis_max is not None
            and self.y_axis_min >= self.y_axis_max
        ):
            raise ValueError("Invalid axis bounds")
        if pie and any(
            field is not None
            for field in (
                self.x_axis_label,
                self.y_axis_label,
                self.y_axis_min,
                self.y_axis_max,
            )
        ):
            raise ValueError("Pie charts do not have axes")
        keys = {category}
        for series in self.series:
            series_keys = {series.data_key}
            if series.band:
                if self.chart_type != "line":
                    raise ValueError("Bands require a line chart")
                series_keys.update((series.band.lower_key, series.band.upper_key))
                if len(series_keys) != 3:
                    raise ValueError("Band keys must be distinct")
            if keys & series_keys:
                raise ValueError("Chart keys must be distinct")
            keys.update(series_keys)
        for row in self.data:
            if row.keys() != keys:
                raise ValueError("Unexpected or missing chart data key")
            if self.chart_type == "scatter" and not isinstance(row[category], float):
                raise ValueError("Scatter requires numeric coordinates")
            for series in self.series:
                value = row[series.data_key]
                if not isinstance(value, float) or (pie and value < 0):
                    raise ValueError("Invalid chart value")
                if series.band:
                    low, high = row[series.band.lower_key], row[series.band.upper_key]
                    if (
                        not isinstance(low, float)
                        or not isinstance(high, float)
                        or not low <= value <= high
                    ):
                        raise ValueError("Invalid uncertainty band")
        if pie and not any(row[self.series[0].data_key] for row in self.data):
            raise ValueError("Pie requires a positive value")
        return self


def _unique_fields(pairs: list[tuple[str, object]]) -> dict[str, object]:
    fields = dict(pairs)
    if len(fields) != len(pairs):
        raise ValueError("Duplicate Chart field")
    return fields


def parse_chart(declaration: str) -> ChartData | None:
    """Accept a bounded standalone Chart declaration with one JSON object."""
    prefix = "<Chart content={"
    if len(declaration) > MAX_CHART_LENGTH or not declaration.startswith(prefix):
        return None
    # The outer braces belong to the declaration. The inner braces belong to JSON.
    body = declaration[len(prefix) :].lstrip()
    if not body.startswith("{"):
        return None
    try:
        value, end = json.JSONDecoder(object_pairs_hook=_unique_fields).raw_decode(body)
        if not re.fullmatch(r"\s*\}\s*/>\s*", body[end:]):
            return None
        return ChartData.model_validate(value)
    except (ValueError, RecursionError, OverflowError):
        return None
