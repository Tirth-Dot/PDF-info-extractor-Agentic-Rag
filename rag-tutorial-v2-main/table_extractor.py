"""
PDF Table Extractor Module
Extracts both text and table data from PDFs.
- For text-based PDFs: uses pdfplumber for table-aware extraction
- For scanned/image PDFs: uses PyMuPDF + Tesseract OCR with column-clustering
  to reconstruct table structures from spatial word positions.
Tables are converted to Markdown format for better LLM comprehension.
"""

import os
import logging
from pathlib import Path
from typing import List, Dict, Tuple, Optional
from collections import defaultdict

from langchain_core.documents import Document

logger = logging.getLogger(__name__)

# Tesseract OCR path on Windows
TESSERACT_PATH = r"C:\Program Files\Tesseract-OCR\tesseract.exe"


# ── Markdown table formatting ──────────────────────────────────────────

def _table_to_markdown(table: list) -> str:
    """Convert a list-of-lists table to Markdown pipe format."""
    if not table or len(table) < 1:
        return ""
    cleaned = []
    for row in table:
        cleaned.append([
            str(cell).replace("\n", " ").strip() if cell else ""
            for cell in row
        ])
    max_cols = max(len(r) for r in cleaned)
    for row in cleaned:
        while len(row) < max_cols:
            row.append("")
    if max_cols == 0:
        return ""
    lines = []
    lines.append("| " + " | ".join(cleaned[0]) + " |")
    lines.append("| " + " | ".join(["---"] * max_cols) + " |")
    for row in cleaned[1:]:
        lines.append("| " + " | ".join(row) + " |")
    return "\n".join(lines)


# ── Scanned-PDF detection ──────────────────────────────────────────────

def _is_scanned_pdf(pdf_path: str) -> bool:
    """Check if a PDF is image-based by testing first few pages for text."""
    try:
        import pdfplumber
        with pdfplumber.open(pdf_path) as pdf:
            for i in range(min(3, len(pdf.pages))):
                text = pdf.pages[i].extract_text()
                if text and len(text.strip()) > 20:
                    return False
        return True
    except Exception:
        return False


# ── Column-clustering table detection from Tesseract TSV ───────────────

def _cluster_x_positions(words: list, gap_threshold: int = 80) -> List[int]:
    """
    Cluster word x-positions into column boundaries.
    Words whose x-positions are within gap_threshold pixels of each other
    are considered part of the same column.
    Returns sorted list of column-start x-positions.
    """
    if not words:
        return []
    x_positions = sorted(set(w['left'] for w in words))
    if not x_positions:
        return []
    
    clusters = [[x_positions[0]]]
    for x in x_positions[1:]:
        if x - clusters[-1][-1] < gap_threshold:
            clusters[-1].append(x)
        else:
            clusters.append([x])
    
    # Use the median x of each cluster as the column position
    col_starts = []
    for cluster in clusters:
        col_starts.append(min(cluster))
    return col_starts


def _assign_word_to_column(word_left: int, col_starts: List[int]) -> int:
    """Assign a word to the closest column based on its x-position."""
    best_col = 0
    best_dist = abs(word_left - col_starts[0])
    for i, cs in enumerate(col_starts):
        dist = abs(word_left - cs)
        if dist < best_dist:
            best_dist = dist
            best_col = i
    return best_col


def _detect_table_regions_from_tsv(tsv_data: dict, page_width: int) -> List[Dict]:
    """
    Analyze Tesseract TSV data to detect table regions and extract them
    as structured Markdown tables.
    
    Strategy:
    1. Group words by block_num and line_num
    2. Find blocks where multiple lines have words spread across 3+ columns
    3. For those blocks, cluster x-positions to determine column boundaries
    4. Assign words to columns and build row/column grid
    """
    # Group words by (block_num, line_num)
    lines_by_block = defaultdict(lambda: defaultdict(list))
    for i in range(len(tsv_data['text'])):
        text = tsv_data['text'][i].strip()
        if not text:
            continue
        block = tsv_data['block_num'][i]
        line = tsv_data['line_num'][i]
        lines_by_block[block][line].append({
            'text': text,
            'left': tsv_data['left'][i],
            'top': tsv_data['top'][i],
            'width': tsv_data['width'][i],
            'height': tsv_data['height'][i],
        })
    
    tables = []
    
    for block_num, lines in lines_by_block.items():
        if len(lines) < 3:
            continue
        
        # Collect all words in this block
        all_words = []
        for line_num, words in lines.items():
            all_words.extend(words)
        
        if not all_words:
            continue
        
        # Check if words span a wide range of x-positions (table indicator)
        x_min = min(w['left'] for w in all_words)
        x_max = max(w['left'] + w['width'] for w in all_words)
        x_spread = x_max - x_min
        
        if x_spread < page_width * 0.4:
            # Not wide enough to be a real table — likely just a text paragraph
            continue
        
        # Cluster x-positions to find columns
        col_starts = _cluster_x_positions(all_words, gap_threshold=100)
        
        if len(col_starts) < 3:
            # Need at least 3 columns for it to be a meaningful table
            continue
        
        # Build row/column grid
        rows = []
        for line_num in sorted(lines.keys()):
            words = sorted(lines[line_num], key=lambda w: w['left'])
            row = [""] * len(col_starts)
            for word in words:
                col_idx = _assign_word_to_column(word['left'], col_starts)
                if row[col_idx]:
                    row[col_idx] += " " + word['text']
                else:
                    row[col_idx] = word['text']
            rows.append(row)
        
        # Filter out rows that are mostly empty (< 30% columns filled)
        min_filled = max(2, len(col_starts) * 0.3)
        filtered_rows = []
        for row in rows:
            filled = sum(1 for cell in row if cell.strip())
            if filled >= min_filled:
                filtered_rows.append(row)
        
        if len(filtered_rows) >= 2:
            md = _table_to_markdown(filtered_rows)
            if md:
                tables.append({
                    'markdown': md,
                    'block_num': block_num,
                    'num_rows': len(filtered_rows),
                    'num_cols': len(col_starts),
                })
    
    return tables


# ── Key-value pair detection ───────────────────────────────────────────

def _extract_key_value_pairs(text: str) -> str:
    """
    Scan OCR text for common key-value patterns in forms and format them
    clearly for LLM consumption.
    Patterns like: "Label  Value" or "Label: Value" or "(a) Label Value"
    """
    import re
    lines = text.split('\n')
    formatted_lines = []
    
    for line in lines:
        line = line.strip()
        if not line:
            formatted_lines.append("")
            continue
        
        # Detect date patterns: label (DD/MM/YYYY) value
        date_match = re.search(
            r'(.+?)\s*\(DD/MM/YYYY\)\s*(\d{2}/\d{2}/\d{4})',
            line
        )
        if date_match:
            label = date_match.group(1).strip()
            value = date_match.group(2)
            formatted_lines.append(f"**{label}**: {value}")
            continue
        
        # Keep as-is but clean up multiple spaces
        clean = re.sub(r'\s{3,}', '  |  ', line)
        formatted_lines.append(clean)
    
    return '\n'.join(formatted_lines)


# ── OCR pipeline for scanned PDFs ─────────────────────────────────────

def _ocr_page(pdf_path: str, page_num: int) -> Tuple[str, List[Dict]]:
    """
    OCR a single page and return (raw_text, detected_tables).
    Uses PyMuPDF for rendering and Tesseract for OCR + TSV analysis.
    """
    import pymupdf
    import pytesseract
    from PIL import Image
    import io
    
    if os.path.exists(TESSERACT_PATH):
        pytesseract.pytesseract.tesseract_cmd = TESSERACT_PATH
    
    doc = pymupdf.open(pdf_path)
    page = doc[page_num]
    
    # Render at 300 DPI
    mat = pymupdf.Matrix(300/72, 300/72)
    pix = page.get_pixmap(matrix=mat)
    page_width_px = pix.width
    
    img = Image.open(io.BytesIO(pix.tobytes("png")))
    
    # Get raw text with psm 4 (variable-size text, good for forms)
    raw_text = pytesseract.image_to_string(img, config='--oem 3 --psm 4')
    
    # Get TSV data for table structure detection
    tsv_data = pytesseract.image_to_data(
        img, output_type=pytesseract.Output.DICT,
        config='--oem 3 --psm 4'
    )
    
    doc.close()
    
    # Detect tables from TSV spatial data
    tables = _detect_table_regions_from_tsv(tsv_data, page_width_px)
    
    return raw_text, tables


def _extract_scanned_pdf(pdf_path: str) -> List[Document]:
    """Extract content from a scanned PDF using OCR + table detection."""
    import pymupdf
    
    documents = []
    doc = pymupdf.open(pdf_path)
    num_pages = len(doc)
    doc.close()
    
    total_tables = 0
    
    for page_num in range(num_pages):
        try:
            raw_text, tables = _ocr_page(pdf_path, page_num)
            
            if not raw_text or not raw_text.strip():
                continue
            
            num_tables = len(tables)
            total_tables += num_tables
            
            # Build structured content
            parts = []
            
            # Add the key-value formatted text
            formatted_text = _extract_key_value_pairs(raw_text)
            parts.append(formatted_text)
            
            # Add detected tables as Markdown
            if tables:
                parts.append("\n--- Structured Table Data ---\n")
                for t in tables:
                    parts.append(f"\n[TABLE]\n{t['markdown']}\n[/TABLE]\n")
            
            content = "\n".join(parts)
            
            documents.append(Document(
                page_content=content,
                metadata={
                    "source": pdf_path,
                    "page": page_num,
                    "has_tables": num_tables > 0,
                    "table_count": num_tables,
                    "content_type": "ocr_with_tables" if num_tables > 0 else "ocr_text",
                    "extraction_method": "tesseract_ocr"
                }
            ))
            
            log_msg = f"  Page {page_num}: {len(raw_text)} chars"
            if num_tables > 0:
                cols = [t['num_cols'] for t in tables]
                rows = [t['num_rows'] for t in tables]
                log_msg += f", {num_tables} table(s) [{'/'.join(f'{r}r×{c}c' for r,c in zip(rows,cols))}]"
            logger.info(log_msg)
            
        except Exception as e:
            logger.warning(f"  Error on page {page_num}: {e}")
    
    if total_tables > 0:
        logger.info(f"  Total: {total_tables} table(s) from {len(documents)} pages")
    
    return documents


# ── Text-based PDF pipeline (pdfplumber) ───────────────────────────────

def _extract_page_with_pdfplumber(page) -> str:
    """Extract content from a text-based PDF page, preserving table structures."""
    tables = page.extract_tables()
    if not tables:
        text = page.extract_text()
        return text if text else ""

    table_bboxes = [t.bbox for t in page.find_tables()]
    page_height = page.height
    page_width = page.width
    content_pieces = []

    if table_bboxes:
        sorted_bboxes = sorted(table_bboxes, key=lambda b: b[1])
        current_top = 0
        for bbox in sorted_bboxes:
            if bbox[1] > current_top:
                try:
                    cropped = page.crop((0, current_top, page_width, bbox[1]))
                    text = cropped.extract_text()
                    if text and text.strip():
                        content_pieces.append(("text", current_top, text.strip()))
                except Exception:
                    pass
            current_top = bbox[3]
        if current_top < page_height:
            try:
                cropped = page.crop((0, current_top, page_width, page_height))
                text = cropped.extract_text()
                if text and text.strip():
                    content_pieces.append(("text", current_top, text.strip()))
            except Exception:
                pass
        for bbox, table_data in zip(sorted_bboxes, tables):
            md = _table_to_markdown(table_data)
            if md:
                content_pieces.append(("table", bbox[1], md))

    content_pieces.sort(key=lambda x: x[1])
    parts = []
    for ctype, _, content in content_pieces:
        if ctype == "table":
            parts.append(f"\n[TABLE]\n{content}\n[/TABLE]\n")
        else:
            parts.append(content)

    result = "\n\n".join(parts)
    if not result.strip():
        text = page.extract_text()
        return text if text else ""
    return result


def _extract_text_pdf(pdf_path: str) -> List[Document]:
    """Extract content from a text-based PDF using pdfplumber."""
    documents = []
    try:
        import pdfplumber
        with pdfplumber.open(pdf_path) as pdf:
            total_tables = 0
            for page_num, page in enumerate(pdf.pages):
                try:
                    num_tables = len(page.find_tables())
                    total_tables += num_tables
                    content = _extract_page_with_pdfplumber(page)
                    if content and content.strip():
                        documents.append(Document(
                            page_content=content,
                            metadata={
                                "source": pdf_path,
                                "page": page_num,
                                "has_tables": num_tables > 0,
                                "table_count": num_tables,
                                "content_type": "hybrid" if num_tables > 0 else "text",
                                "extraction_method": "pdfplumber"
                            }
                        ))
                except Exception as e:
                    logger.warning(f"  Error on page {page_num}: {e}")
                    try:
                        text = page.extract_text()
                        if text and text.strip():
                            documents.append(Document(
                                page_content=text,
                                metadata={
                                    "source": pdf_path,
                                    "page": page_num,
                                    "has_tables": False, "table_count": 0,
                                    "content_type": "text_fallback",
                                    "extraction_method": "pdfplumber_fallback"
                                }
                            ))
                    except Exception:
                        pass
            if total_tables > 0:
                logger.info(f"  Total: {total_tables} table(s) from {len(documents)} pages")
    except Exception as e:
        logger.error(f"Failed to open PDF: {pdf_path} - {e}")
    return documents


# ── Public API ─────────────────────────────────────────────────────────

def extract_tables_from_pdf(pdf_path: str) -> List[Document]:
    """Extract documents from a single PDF. Auto-detects scanned vs text-based."""
    is_scanned = _is_scanned_pdf(pdf_path)
    if is_scanned:
        logger.info(f"  Scanned PDF detected → OCR pipeline")
        return _extract_scanned_pdf(pdf_path)
    else:
        logger.info(f"  Text-based PDF → pdfplumber pipeline")
        return _extract_text_pdf(pdf_path)


def load_documents_with_tables(data_path: str) -> List[Document]:
    """
    Load all PDFs from a directory with table extraction support.
    Main entry point replacing PyPDFDirectoryLoader.
    """
    data_dir = Path(data_path)
    if not data_dir.exists():
        logger.warning(f"Data directory does not exist: {data_path}")
        return []
    pdf_files = sorted(data_dir.glob("*.pdf"))
    if not pdf_files:
        logger.warning(f"No PDF files found in {data_path}")
        return []

    logger.info(f"Processing {len(pdf_files)} PDF(s) with table extraction...")
    all_documents = []
    for pdf_path in pdf_files:
        logger.info(f"Processing: {pdf_path.name}")
        docs = extract_tables_from_pdf(str(pdf_path))
        if docs:
            has_tables = any(d.metadata.get("has_tables") for d in docs)
            all_documents.extend(docs)
            logger.info(f"  → {len(docs)} pages" + (" (tables detected)" if has_tables else ""))
        else:
            logger.warning(f"  → No content extracted from {pdf_path.name}")

    logger.info(f"Done: {len(all_documents)} pages from {len(pdf_files)} files")
    return all_documents
