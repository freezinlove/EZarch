"""Paper-space facts: which objects fall outside the printed page."""
import ezdxf
import pytest
from ezarch.cad import plot
from ezarch.drafting import Drawing


def test_objects_outside_the_page_are_listed_with_paper_boxes(tmp_path):
    d = Drawing((0, 0, 42000, 29700), scale=100, title="probe", number="K-24", margin=0)
    inside, = d.text((12000, 10000), "inside", size=3)
    above, = d.text((25400, 31420), "2", size=5)
    below, = d.text((16600, -1400), "5", size=5)
    low_line, = d.line((7400, -1600), (34600, -1600))
    report = d.save(tmp_path / "sheet", formats={"png"})

    assert report["width_mm"] == pytest.approx(420)
    assert report["height_mm"] == pytest.approx(297)
    fact = report["outside_sheet"]
    assert fact["count"] == 3
    handles = {item["handle"] for item in fact["items"]}
    assert handles == {above.dxf.handle, below.dxf.handle, low_line.dxf.handle}
    assert inside.dxf.handle not in handles

    by_handle = {item["handle"]: item for item in fact["items"]}
    assert by_handle[above.dxf.handle]["box_mm"][1] > 297           # above the page
    assert by_handle[below.dxf.handle]["box_mm"][3] < 0            # below the page
    assert by_handle[below.dxf.handle]["type"] == "TEXT"
    assert by_handle[low_line.dxf.handle]["type"] == "LWPOLYLINE"


def test_sheet_content_of_common_types_is_not_reported(tmp_path):
    d = Drawing((0, 0, 42000, 29700), scale=100, margin=0)
    d.rect(2000, 2000, 20000, 16000)
    d.text((12000, 10000), "plain", size=3)
    d.text((10000, 8000), "rotated", size=4, rotation=30)
    d.rect(4000, 4000, 6000, 6000, fill="#000000")
    doc = d.doc
    mtext = doc.modelspace().add_mtext("mtext inside").set_location((12000, 6000))
    mtext.dxf.char_height = 300
    doc.modelspace().add_linear_dim(base=(15000, 4000), p1=(10000, 2000), p2=(14000, 2000),
                                    dimstyle="EZDXF").render()
    block = doc.blocks.new("TAGBOX")
    block.add_lwpolyline([(0, 0), (800, 0), (800, 800), (0, 800)], close=True)
    doc.modelspace().add_blockref("TAGBOX", (20000, 15000))

    report = d.save(tmp_path / "content", formats={"png"})
    assert report["outside_sheet"]["count"] == 0
    assert report["outside_sheet"]["items"] == []


def test_no_print_scale_means_no_page_and_no_key(tmp_path):
    doc = ezdxf.new()
    doc.units = ezdxf.units.MM
    doc.modelspace().add_line((0, 0), (5000, 0))
    report = plot(doc, tmp_path / "preview", formats={"png"})
    assert "outside_sheet" not in report
