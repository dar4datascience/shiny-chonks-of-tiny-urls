import json
from pathlib import Path

import make_qr_sheets as m
import segno

ROOT = Path(__file__).resolve().parent.parent
VALID = {"slug": "music", "url": "https://example.com/"}


def entries(n: int) -> list[dict]:
    return [{"slug": f"s{i}", "url": f"https://example.com/{i}"} for i in range(n)]


def test_validate_accepts_valid_sample():
    assert m.validate([VALID, {"slug": "a-b", "url": "http://x.org", "label": "L"}]) == []


def test_validate_real_data():
    assert m.validate(json.loads((ROOT / "redirects.json").read_text(encoding="utf-8"))) == []


def test_validate_flags_duplicate_slug():
    assert m.validate([VALID, VALID]) == ['entry 1 ("music"): duplicate slug']


def test_validate_flags_bad_slug():
    assert m.validate([{"slug": "Music", "url": "https://a.com"}])
    assert m.validate([{"slug": "-a", "url": "https://a.com"}])


def test_validate_flags_bad_urls():
    assert m.validate([{"slug": "a", "url": "javascript:alert(1)"}])
    assert m.validate([{"slug": "a", "url": "/relative"}])
    assert m.validate([{"slug": "a", "url": ""}])


def test_validate_flags_unknown_key():
    assert m.validate([{"slug": "a", "URL": "https://a.com"}])


def test_validate_flags_non_list_and_empty():
    assert m.validate({"slug": "a"})
    assert m.validate([])


def test_validate_flags_non_string_label():
    assert m.validate([{**VALID, "label": 5}])


def test_cell_origin_corners():
    assert m.cell_origin(0) == (0, m.MARGIN, m.MARGIN)
    page, x, y = m.cell_origin(7)
    assert page == 0
    assert x == m.MARGIN + m.CELL_W
    assert y == m.MARGIN + 3 * m.CELL_H
    assert m.cell_origin(8) == (1, m.MARGIN, m.MARGIN)


def test_cells_inside_margins_and_disjoint():
    rects = []
    for i in range(m.PER_PAGE):
        _, x, y = m.cell_origin(i)
        assert x >= m.MARGIN and y >= m.MARGIN
        assert x + m.CELL_W <= m.PAGE_W - m.MARGIN + 1e-9
        assert y + m.CELL_H <= m.PAGE_H - m.MARGIN + 1e-9
        rects.append((x, y, x + m.CELL_W, y + m.CELL_H))
    for i, a in enumerate(rects):
        for b in rects[i + 1 :]:
            assert (
                a[2] <= b[0] + 1e-9
                or b[2] <= a[0] + 1e-9
                or a[3] <= b[1] + 1e-9
                or b[3] <= a[1] + 1e-9
            )


def test_page_counts():
    for n, pages in [(1, 1), (8, 1), (9, 2), (17, 3)]:
        assert m.build_pdf(entries(n)).pages_count == pages


def test_pdf_bytes_start_with_header():
    assert bytes(m.build_pdf(entries(1)).output()).startswith(b"%PDF")


def test_non_latin1_url_renders():
    pdf = m.build_pdf([{"slug": "a", "url": "https://example.com/" + "é–日" * 80}])
    assert bytes(pdf.output()).startswith(b"%PDF")


def test_short_url_and_payload():
    assert m.short_url("music") == "https://redirects.dar4datascience.com/music"
    qr = segno.make(m.short_url("music"), error="m", boost_error=False, micro=False)
    assert qr.designator  # version designator exists, payload encodes the short URL


def test_main_unknown_slug(tmp_path):
    out = tmp_path / "x.pdf"
    assert m.main(["--only", "nope", "--output", str(out)]) == 1
    assert not out.exists()


def test_main_writes_file(tmp_path):
    out = tmp_path / "sub" / "x.pdf"
    assert m.main(["--only", "music", "--output", str(out)]) == 0
    assert out.read_bytes().startswith(b"%PDF")


def test_main_rejects_invalid_input(tmp_path):
    bad = tmp_path / "bad.json"
    bad.write_text('[{"slug": "A", "url": "x"}]')
    assert m.main(["--input", str(bad), "--output", str(tmp_path / "x.pdf")]) == 1
