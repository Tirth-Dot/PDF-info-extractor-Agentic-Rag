"""
Table Extractor - Extracts tables from PDF pages using pdfplumber.
Converts tables to Markdown format and Header:Value fact format for optimal LLM comprehension.
"""

import logging
from typing import List, Dict, Optional, Tuple

logger = logging.getLogger(__name__)


def extract_tables_from_page(page) -> List[Dict]:
    """
    Extract all tables from a pdfplumber page object.

    Args:
        page: A pdfplumber page object.

    Returns:
        List of dicts, each with keys:
            - "markdown": The table in Markdown format.
            - "facts": The table rows as "Header: Value" fact strings.
            - "row_count": Number of data rows.
            - "col_count": Number of columns.
    """
    tables = page.extract_tables()
    if not tables:
        return []

    results = []
    for table_idx, table in enumerate(tables):
        if not table or len(table) < 2:
            continue  # Skip empty or header-only tables

        # Clean cells: replace None with empty string, strip whitespace
        cleaned = []
        for row in table:
            cleaned.append([_clean_cell(cell) for cell in row])

        # Detect headers (first row)
        headers = cleaned[0]
        data_rows = cleaned[1:]

        # Skip if all headers are empty
        if all(h == "" for h in headers):
            if len(data_rows) > 0:
                headers = data_rows[0]
                data_rows = data_rows[1:]
            else:
                continue

        markdown = _table_to_markdown(headers, data_rows)
        facts = _table_to_facts(headers, data_rows)

        results.append({
            "markdown": markdown,
            "facts": facts,
            "row_count": len(data_rows),
            "col_count": len(headers),
            "table_index": table_idx,
        })

    return results


def _clean_cell(cell) -> str:
    """Clean a single table cell."""
    if cell is None:
        return ""
    text = str(cell).strip()
    # Collapse multiple whitespace/newlines into single space
    text = " ".join(text.split())
    return text


def _table_to_markdown(headers: List[str], data_rows: List[List[str]]) -> str:
    """
    Convert table to Markdown format.

    Example:
        | Company | Revenue | EBITDA |
        |---------|---------|--------|
        | Apple   | 100B    | 30B    |
    """
    # Build header row
    header_line = "| " + " | ".join(headers) + " |"
    separator = "| " + " | ".join(["---"] * len(headers)) + " |"

    # Build data rows
    row_lines = []
    for row in data_rows:
        # Pad row if it has fewer columns than headers
        padded = row + [""] * (len(headers) - len(row))
        row_lines.append("| " + " | ".join(padded[:len(headers)]) + " |")

    return "\n".join([header_line, separator] + row_lines)


def _table_to_facts(headers: List[str], data_rows: List[List[str]]) -> str:
    """
    Convert table to Header:Value fact format for better LLM comprehension.

    Example:
        Row 1: Company: Apple, Revenue: 100B, EBITDA: 30B
        Row 2: Company: Google, Revenue: 80B, EBITDA: 25B
    """
    facts = []
    for i, row in enumerate(data_rows):
        padded = row + [""] * (len(headers) - len(row))
        pairs = []
        for header, value in zip(headers, padded[:len(headers)]):
            if header and value:  # Only include non-empty pairs
                pairs.append(f"{header}: {value}")
        if pairs:
            facts.append(f"Row {i + 1}: " + ", ".join(pairs))

    return "\n".join(facts)


def get_table_regions(page) -> List[Tuple[float, float, float, float]]:
    """
    Get bounding boxes of all tables on a page.
    Returns list of (x0, top, x1, bottom) tuples.
    Used to identify which text regions are NOT inside tables.
    """
    table_settings = {
        "vertical_strategy": "lines",
        "horizontal_strategy": "lines",
    }
    try:
        tables = page.find_tables(table_settings=table_settings)
        return [table.bbox for table in tables]
    except Exception:
        # Fallback: try text strategy
        try:
            table_settings = {
                "vertical_strategy": "text",
                "horizontal_strategy": "text",
            }
            tables = page.find_tables(table_settings=table_settings)
            return [table.bbox for table in tables]
        except Exception as e:
            logger.debug(f"Could not find table regions: {e}")
            return []


def get_non_table_text(page, table_regions: List[Tuple]) -> str:
    """
    Extract text from a page that is NOT inside any table region.
    This prevents duplicate text (table content appearing both as
    raw text and as structured Markdown).
    """
    if not table_regions:
        return page.extract_text() or ""

    # Get the full page bbox
    page_bbox = (0, 0, page.width, page.height)

    # Crop out table areas and extract remaining text
    # Strategy: extract text from regions above, between, and below tables
    text_parts = []

    # Sort table regions by vertical position (top)
    sorted_regions = sorted(table_regions, key=lambda r: r[1])

    current_top = 0
    for (x0, top, x1, bottom) in sorted_regions:
        if top > current_top:
            # Extract text between current position and table top
            try:
                crop = page.crop((0, current_top, page.width, top))
                text = crop.extract_text()
                if text:
                    text_parts.append(text.strip())
            except Exception:
                pass
        current_top = bottom

    # Extract text below the last table
    if current_top < page.height:
        try:
            crop = page.crop((0, current_top, page.width, page.height))
            text = crop.extract_text()
            if text:
                text_parts.append(text.strip())
        except Exception:
            pass

    return "\n".join(text_parts)
