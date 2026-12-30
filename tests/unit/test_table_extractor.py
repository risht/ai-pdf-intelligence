import pymupdf
import pytest

from app.extraction.table_extractor import LineItem, TableExtractor

HEADER = ["Description", "Quantity", "Unit Price", "Amount"]


def draw_table(page, rows):
    """Draw a table with borders, like one in a digital invoice."""
    for r, row in enumerate(rows):
        for c, value in enumerate(row):
            x, y = 50 + c * 120, 100 + r * 30
            page.draw_rect(pymupdf.Rect(x, y, x + 120, y + 30))
            page.insert_text((x + 5, y + 20), value, fontsize=11)


def test_extracts_line_items():
    with pymupdf.open() as document:
        page = document.new_page()
        draw_table(page, [
            HEADER,
            ["Keyboard", "2", "1,500.00", "3,000.00"],
            ["Monitor", "1", "5,450.00", "5,450.00"],
        ])

        items = TableExtractor().extract(page)

    assert items == [
        LineItem("Keyboard", 2.0, 1500.0, 3000.0),
        LineItem("Monitor", 1.0, 5450.0, 5450.0),
    ]


def test_extracts_single_line_item():
    with pymupdf.open() as document:
        page = document.new_page()
        draw_table(page, [HEADER, ["Mouse", "2", "500.00", "1,000.00"]])

        items = TableExtractor().extract(page)

    assert items == [LineItem("Mouse", 2.0, 500.0, 1000.0)]


def test_page_without_table_returns_empty_list():
    with pymupdf.open() as document:
        page = document.new_page()
        page.insert_text((72, 72), "No table here")

        assert TableExtractor().extract(page) == []


def test_ignores_other_tables():
    with pymupdf.open() as document:
        page = document.new_page()
        draw_table(page, [["Name", "Phone"], ["Asha", "12345"]])

        assert TableExtractor().extract(page) == []


def test_invalid_number_raises_error():
    with pymupdf.open() as document:
        page = document.new_page()
        draw_table(page, [HEADER, ["Mouse", "two", "500.00", "1,000.00"]])

        with pytest.raises(ValueError):
            TableExtractor().extract(page)