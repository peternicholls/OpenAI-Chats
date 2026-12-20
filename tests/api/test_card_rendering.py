"""Regression cases for exported metric and report cards."""

import pytest

from api.services.formatting_service import build_render_segments


def test_metric_card_uses_literal_rows_and_numeric_widths():
    source = """<card gap={3}>
<row gap={0} height={22} clip={true}>
<box background="#6486C9" width={`${1250/2000*100}%`}/>
<box background="#45A383" flex={1}/>
</row>
{#each [{name:"Sample",n:1250,c:"#6486C9"}] as r}
<row align="center">
<box size="10px" background={r.c} radius="sm"/>
<text>{r.name}</text><spacer/>
<text tabularNums={true}>{r.n.toLocaleString("en-GB")}</text>
<text width="53px" textAlign="end">{(r.n/2000*100).toFixed(2)}%</text>
</row>
{/each}
</card>"""
    (segment,) = build_render_segments(source, [])
    assert segment.kind == "layout"
    bar, row = segment.node.children
    assert bar.clip and float(bar.children[0].width.rstrip("%")) == 62.5
    assert bar.children[1].flex
    assert [child.children[0].text for child in row.children if child.kind == "text"] == [
        "Sample", "1,250", "62.50%"
    ]


def test_report_card_keeps_heading_table_and_chart_together():
    source = """<card gap={2}>
<row align="center"><icon name="terminal" size="xl"/>**Report**<spacer/>
<badge color="secondary">Complete</badge></row>
<divider/>
| Metric | Value |
|---|---:|
| Responses | 114 |
<Chart content={{"chartType":"bar","xKey":"label","series":[{"dataKey":"value","valueFormat":"compact"}],"data":[{"label":"One","value":114}]}}/>
</card>"""
    (segment,) = build_render_segments(source, [])
    assert segment.kind == "layout"
    row, _, table, chart = segment.node.children
    assert row.children[0].icon == "terminal"
    assert "| Responses | 114 |" in table.text
    assert chart.chart.data[0]["value"] == 114


@pytest.mark.parametrize("expr", ["125/0", "101", "window.alert(1)", "x.constructor()"])
def test_invalid_width_keeps_source(expr):
    source = '<card><box width={`${' + expr + '}%`}/></card>'
    (segment,) = build_render_segments(source, [])
    assert segment.kind == "fallback"
    assert source in segment.model_dump().values()
