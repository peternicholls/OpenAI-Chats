"""Synthetic saved-gallery fixtures. No browser scripts or real conversations."""

import xml.etree.ElementTree as ET

import pytest

from chatgpt_archive.gallery import draw, parse_gallery, template_key
from chatgpt_archive.static_figure import static_figure

PALETTE = ["#225588", "#993322", "#44aa77", "#886688", "#bb2211"]


def test_stacks_preserve_supplied_counts_and_normalise_by_column():
    data = "[[10,30,10],[40,30,30]]"
    ordinary, normal = [ET.fromstring(draw(i, data, PALETTE, False)) for i in [0, 1]]
    assert ordinary.get("viewBox") == "0 0 360 215"
    assert [
        int(bar.get("height")) for bar in ordinary.findall("rect[@width='40']")
    ] == [
        14,
        42,
        14,
        56,
        42,
        42,
    ]
    assert [int(bar.get("height")) for bar in normal.findall("rect[@width='40']")] == [
        28,
        84,
        28,
        56,
        42,
        42,
    ]
    with pytest.raises(ValueError):
        draw(1, "[[0,0,0]]", PALETTE, False)


@pytest.mark.parametrize(
    ("index", "literal", "tag", "count"),
    [
        (2, "[3,6,8]", "path", 2),
        (3, "[8,6,7,5]", "rect", 4),
        (4, "[[5,15,50,65,90]]", "rect", 1),
        (5, "[0,1,2]", "path", 3),
        (6, '[["Initial",40],["Delta",-3]]', "rect", 2),
        (9, '[[10,20,30,40,1,"Label"]]', "rect", 1),
        (11, '[["Total",300],["Subset",200]]', "rect", 2),
        (13, '[["Sample",4,3,8]]', "rect", 1),
        (14, "[[22,26],[25,30]]", "circle", 4),
        (15, "[[44,40]]", "circle", 2),
        (16, "[[1,2,9],[4,5,16]]", "circle", 2),
        (17, "[12,24]", "circle", 2),
        (18, "[[20,40]]", "rect", 4),
        (19, "[[1,3,4],[6,7,8]]", "path", 2),
        (20, "[4,3,2,1]", "circle", 4),
    ],
)
def test_gallery_geometry_is_static(index, literal, tag, count):
    svg = draw(index, literal, PALETTE, True)
    assert len(ET.fromstring(svg).findall(tag)) == count
    assert static_figure(svg) and static_figure(svg, "#e2e8f0")


def test_unknown_or_active_application_is_inert():
    source = (
        '<AppBlock title="Example" app_block_id="statistical-explorer">'
        "<script>const names=["
        + ",".join(['"Test"'] * 22)
        + "];alert(1)</script></AppBlock>"
    )
    assert parse_gallery(source) is None
    assert parse_gallery(source * 200) is None
    assert template_key("a=[1,2]") == template_key("a=[10,20]")
    assert template_key("a=[1,2]") != template_key("a=[1,2];alert(1)")


def test_inspection_coordinates_match_stack_and_preserve_percentages():
    marks = []
    draw(1, "[[20,40,20]]", PALETTE, False, marks)
    assert [mark.value for mark in marks] == ["25.0%", "50.0%", "25.0%"]
    assert all(0 < mark.x < 1 and 0 < mark.y < 1 for mark in marks)
    assert marks[1].height == pytest.approx(70 / 215, abs=0.00001)
