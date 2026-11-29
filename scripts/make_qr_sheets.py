"""Render every short URL from redirects.json as a vector QR code on printable A4 pages."""

import argparse
import json
import math
import re
import sys
from pathlib import Path
from urllib.parse import urlparse

import segno
from fpdf import FPDF

BASE_URL = "https://redirects.dar4datascience.com"

PAGE_W, PAGE_H = 210.0, 297.0
MARGIN = 10.0
COLS, ROWS = 2, 4
PER_PAGE = COLS * ROWS
CELL_W = (PAGE_W - 2 * MARGIN) / COLS
CELL_H = (PAGE_H - 2 * MARGIN) / ROWS
QR_SIDE = 48.0
QR_TOP = 3.0
QR_BORDER = 4
CAPTION_PAD = 3.0

ALLOWED_KEYS = {"slug", "url", "label"}
SLUG_PATTERN = re.compile(r"^[a-z0-9]+(?:-[a-z0-9]+)*$")
MAX_SLUG_LENGTH = 64

DEFAULT_INPUT = Path(__file__).resolve().parent.parent / "redirects.json"
DEFAULT_OUTPUT = Path("output/qr-sheets.pdf")


def validate(entries: object) -> list[str]:
    if not isinstance(entries, list):
        return ["top level must be an array"]
    if not entries:
        return ["top level array must not be empty"]

    errors: list[str] = []
    seen: set[str] = set()
    for index, entry in enumerate(entries):
        if not isinstance(entry, dict):
            errors.append(f"entry {index}: must be an object")
            continue
        slug = entry.get("slug")
        name = slug if isinstance(slug, str) else "?"

        def fail(message: str, index: int = index, name: str = name) -> None:
            errors.append(f'entry {index} ("{name}"): {message}')

        for key in entry:
            if key not in ALLOWED_KEYS:
                fail(f'unknown key "{key}"')

        if not isinstance(slug, str):
            fail("slug must be a string")
        else:
            if not 1 <= len(slug) <= MAX_SLUG_LENGTH or not SLUG_PATTERN.fullmatch(slug):
                fail(
                    f"invalid slug (must match {SLUG_PATTERN.pattern}, length 1-{MAX_SLUG_LENGTH})"
                )
            if slug in seen:
                fail("duplicate slug")
            seen.add(slug)

        url = entry.get("url")
        if not isinstance(url, str):
            fail("url must be a string")
        else:
            parsed = urlparse(url)
            if parsed.scheme not in ("http", "https") or not parsed.netloc:
                fail("url must be an absolute http(s) URL")

        if "label" in entry and not isinstance(entry["label"], str):
            fail("label must be a string")
    return errors


def short_url(slug: str) -> str:
    return f"{BASE_URL}/{slug}"


def cell_origin(index: int) -> tuple[int, float, float]:
    page, slot = divmod(index, PER_PAGE)
    row, col = divmod(slot, COLS)
    return page, MARGIN + col * CELL_W, MARGIN + row * CELL_H


def latin1_safe(text: str) -> str:
    return text.encode("latin-1", errors="replace").decode("latin-1")


def wrap_text(pdf: FPDF, text: str, max_width: float, max_lines: int) -> list[str]:
    lines: list[str] = []
    rest = text
    while rest and len(lines) < max_lines:
        if pdf.get_string_width(rest) <= max_width:
            lines.append(rest)
            rest = ""
            break
        end = len(rest)
        while end > 1 and pdf.get_string_width(rest[:end]) > max_width:
            end -= 1
        lines.append(rest[:end])
        rest = rest[end:]
    if rest:
        last = lines[-1]
        while last and pdf.get_string_width(last + "...") > max_width:
            last = last[:-1]
        lines[-1] = last + "..."
    return lines


def draw_qr(pdf: FPDF, payload: str, x: float, y: float) -> None:
    qr = segno.make(payload, error="m", boost_error=False, micro=False)
    width, _ = qr.symbol_size(scale=1, border=QR_BORDER)
    module = QR_SIDE / width
    pdf.set_fill_color(0, 0, 0)
    for row_index, row in enumerate(qr.matrix_iter(scale=1, border=QR_BORDER)):
        run_start: int | None = None
        for col_index, dark in enumerate([*row, 0]):
            if dark and run_start is None:
                run_start = col_index
            elif not dark and run_start is not None:
                pdf.rect(
                    x + run_start * module,
                    y + row_index * module,
                    (col_index - run_start) * module,
                    module,
                    style="F",
                )
                run_start = None


def draw_cut_lines(pdf: FPDF) -> None:
    pdf.set_draw_color(190, 190, 190)
    pdf.set_line_width(0.2)
    pdf.set_dash_pattern(dash=2, gap=2)
    grid_right = MARGIN + COLS * CELL_W
    grid_bottom = MARGIN + ROWS * CELL_H
    for col in range(1, COLS):
        x = MARGIN + col * CELL_W
        pdf.line(x, MARGIN, x, grid_bottom)
    for row in range(1, ROWS):
        y = MARGIN + row * CELL_H
        pdf.line(MARGIN, y, grid_right, y)
    pdf.set_dash_pattern()


def build_pdf(entries: list[dict]) -> FPDF:
    pdf = FPDF(orientation="P", unit="mm", format="A4")
    pdf.set_auto_page_break(False)
    pdf.set_margin(0)
    pdf.set_title("tiny-urls QR sheets")

    for page_index in range(math.ceil(len(entries) / PER_PAGE)):
        pdf.add_page()
        draw_cut_lines(pdf)
        for index in range(page_index * PER_PAGE, min(len(entries), (page_index + 1) * PER_PAGE)):
            entry = entries[index]
            _, cell_x, cell_y = cell_origin(index)
            url = short_url(entry["slug"])
            draw_qr(pdf, url, cell_x + (CELL_W - QR_SIDE) / 2, cell_y + QR_TOP)

            text_x = cell_x + CAPTION_PAD
            text_w = CELL_W - 2 * CAPTION_PAD
            text_y = cell_y + QR_TOP + QR_SIDE + 2

            pdf.set_text_color(0, 0, 0)
            pdf.set_font("Helvetica", style="B", size=10)
            pdf.set_xy(text_x, text_y)
            pdf.cell(text_w, 4.5, latin1_safe(url.removeprefix("https://")), align="C")

            pdf.set_text_color(70, 70, 70)
            pdf.set_font("Helvetica", size=6.5)
            lines = wrap_text(pdf, latin1_safe(entry["url"]), text_w, max_lines=2)
            for line_no, line in enumerate(lines):
                pdf.set_xy(text_x, text_y + 5.5 + line_no * 3)
                pdf.cell(text_w, 3, line, align="C")
    return pdf


def parse_args(argv: list[str] | None) -> argparse.Namespace:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--only", nargs="+", metavar="SLUG", help="only render these slugs")
    parser.add_argument("--input", type=Path, default=DEFAULT_INPUT, help="redirects JSON file")
    parser.add_argument("--output", type=Path, default=DEFAULT_OUTPUT, help="output PDF path")
    return parser.parse_args(argv)


def main(argv: list[str] | None = None) -> int:
    args = parse_args(argv)
    try:
        entries = json.loads(args.input.read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError) as exc:
        print(f"error: cannot read {args.input}: {exc}", file=sys.stderr)
        return 1

    errors = validate(entries)
    if errors:
        print("\n".join(errors), file=sys.stderr)
        return 1

    if args.only:
        known = {entry["slug"] for entry in entries}
        unknown = [slug for slug in args.only if slug not in known]
        if unknown:
            print(f"error: unknown slug(s): {', '.join(unknown)}", file=sys.stderr)
            return 1
        entries = [entry for entry in entries if entry["slug"] in set(args.only)]
    if not entries:
        print("error: nothing to render", file=sys.stderr)
        return 1

    pdf = build_pdf(entries)
    args.output.parent.mkdir(parents=True, exist_ok=True)
    pdf.output(str(args.output))
    print(f"{len(entries)} codes -> {pdf.pages_count} page(s) -> {args.output}")
    print('Reminder: print at "Actual size / 100%", not "Fit to page".')
    return 0


if __name__ == "__main__":
    sys.exit(main())
