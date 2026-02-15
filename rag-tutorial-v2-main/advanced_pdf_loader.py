"""
Advanced PDF Loader - Custom LangChain document loader that integrates
text, table (Markdown + facts), and image extraction with table-aware chunking.

Tables are treated as atomic units (never split across chunks).
"""

import os
import logging
from typing import List, Optional, Iterator
from pathlib import Path

import pdfplumber
from langchain_core.documents import Document
from langchain_text_splitters import RecursiveCharacterTextSplitter

from table_extractor import extract_tables_from_page, get_table_regions, get_non_table_text

logger = logging.getLogger(__name__)

# Chunking config
TEXT_CHUNK_SIZE = 1200
TEXT_CHUNK_OVERLAP = 200


class AdvancedPDFLoader:
    """
    Loads a single PDF with advanced extraction:
    - Text content (excluding table regions to avoid duplication)
    - Tables as structured Markdown + Header:Value facts (atomic chunks)
    - Image descriptions via VLM captioning
    """

    def __init__(self, file_path: str):
        self.file_path = file_path
        self.file_name = os.path.basename(file_path)

    def load(self) -> List[Document]:
        """Load and process the PDF, returning a list of Documents."""
        documents = []

        try:
            with pdfplumber.open(self.file_path) as pdf:
                total_pages = len(pdf.pages)
                logger.info(f"Processing '{self.file_name}': {total_pages} pages")

                for page_num, page in enumerate(pdf.pages):
                    page_docs = self._process_page(page, page_num, total_pages)
                    documents.extend(page_docs)

        except Exception as e:
            logger.error(f"Failed to process {self.file_path}: {e}", exc_info=True)
            # Fallback: try basic text extraction
            documents = self._fallback_load()

        logger.info(f"Extracted {len(documents)} document chunks from '{self.file_name}'")
        return documents

    def _process_page(self, page, page_num: int, total_pages: int) -> List[Document]:
        """Process a single page: extract text and tables."""
        docs = []
        base_metadata = {
            "source": self.file_path,
            "page": page_num,
            "total_pages": total_pages,
            "file_name": self.file_name,
        }

        # ----- 1. Extract Tables (atomic chunks) -----
        tables = extract_tables_from_page(page)
        table_regions = get_table_regions(page)

        for table_info in tables:
            # Create a rich table document combining Markdown + Facts
            table_content = (
                f"TABLE (from {self.file_name}, page {page_num + 1}):\n\n"
                f"{table_info['markdown']}\n\n"
                f"STRUCTURED DATA:\n{table_info['facts']}"
            )

            table_meta = {
                **base_metadata,
                "type": "table",
                "table_index": table_info["table_index"],
                "row_count": table_info["row_count"],
                "col_count": table_info["col_count"],
            }

            docs.append(Document(page_content=table_content, metadata=table_meta))

        # ----- 2. Extract Images (DISABLED) -----
        # Image extraction has been disabled per user request.
        # Images are ignored to focus on text and tables.

        # ----- 3. Extract Non-Table Text -----
        text = get_non_table_text(page, table_regions)
        if text and text.strip():
            text_meta = {**base_metadata, "type": "text"}
            docs.append(Document(page_content=text.strip(), metadata=text_meta))

        return docs

    def _fallback_load(self) -> List[Document]:
        """Fallback: use pypdf if pdfplumber fails entirely."""
        try:
            from langchain_community.document_loaders import PyPDFLoader
            loader = PyPDFLoader(self.file_path)
            docs = loader.load()
            logger.warning(f"Used fallback PyPDF loader for {self.file_name}")
            return docs
        except Exception as e:
            logger.error(f"Fallback loader also failed for {self.file_name}: {e}")
            return []


class AdvancedPDFDirectoryLoader:
    """
    Loads all PDFs in a directory using AdvancedPDFLoader.
    Applies table-aware chunking: tables stay atomic, text is split normally.
    """

    def __init__(self, directory_path: str):
        self.directory_path = directory_path

    def load(self) -> List[Document]:
        """Load all PDFs and return chunked documents."""
        all_documents = []
        data_path = Path(self.directory_path)

        if not data_path.exists():
            logger.error(f"Directory not found: {self.directory_path}")
            return []

        pdf_files = sorted(data_path.glob("*.pdf"))
        if not pdf_files:
            logger.warning(f"No PDF files found in {self.directory_path}")
            return []

        logger.info(f"Found {len(pdf_files)} PDF files to process")

        for pdf_file in pdf_files:
            logger.info(f"Processing: {pdf_file.name}")
            loader = AdvancedPDFLoader(str(pdf_file))
            docs = loader.load()
            all_documents.extend(docs)

        return all_documents

    def load_and_split(self) -> List[Document]:
        """
        Load all PDFs, then apply table-aware chunking:
        - Table documents are kept as atomic units (no splitting).
        - Image documents are kept as atomic units.
        - Text documents are split with RecursiveCharacterTextSplitter.
        """
        raw_docs = self.load()
        return table_aware_split(raw_docs)


def table_aware_split(documents: List[Document]) -> List[Document]:
    """
    Smart chunking that treats tables and images as atomic units.
    Only text documents are split by the text splitter.
    Oversized atomic chunks (> MAX_ATOMIC_CHUNK_SIZE) are safely split
    to avoid exceeding the embedding model's context window.
    """
    MAX_ATOMIC_CHUNK_SIZE = 2000  # nomic-embed-text context limit (~2048 tokens)

    text_splitter = RecursiveCharacterTextSplitter(
        chunk_size=TEXT_CHUNK_SIZE,
        chunk_overlap=TEXT_CHUNK_OVERLAP,
        length_function=len,
        is_separator_regex=False,
    )

    # Splitter for oversized atomic chunks (larger chunks, less overlap)
    large_chunk_splitter = RecursiveCharacterTextSplitter(
        chunk_size=1500,
        chunk_overlap=150,
        length_function=len,
        is_separator_regex=False,
        separators=["\n\n", "\n", "| ", ", ", " ", ""],
    )

    final_chunks = []
    text_docs = []
    atomic_docs = []  # Tables and images

    for doc in documents:
        doc_type = doc.metadata.get("type", "text")
        if doc_type in ("table", "image"):
            atomic_docs.append(doc)
        else:
            text_docs.append(doc)

    # Split text documents
    if text_docs:
        split_text = text_splitter.split_documents(text_docs)
        final_chunks.extend(split_text)
        logger.info(f"Split {len(text_docs)} text docs into {len(split_text)} chunks")

    # Process atomic docs: keep small ones, split oversized ones
    kept_atomic = 0
    split_atomic = 0
    for doc in atomic_docs:
        if len(doc.page_content) <= MAX_ATOMIC_CHUNK_SIZE:
            final_chunks.append(doc)
            kept_atomic += 1
        else:
            # Oversized table/image — split it safely
            sub_chunks = large_chunk_splitter.split_documents([doc])
            final_chunks.extend(sub_chunks)
            split_atomic += len(sub_chunks)
            logger.info(
                f"Split oversized {doc.metadata.get('type', 'unknown')} chunk "
                f"({len(doc.page_content)} chars) into {len(sub_chunks)} sub-chunks"
            )

    logger.info(
        f"Atomic chunks: {kept_atomic} kept, {split_atomic} from oversized splits. "
        f"Total: {len(final_chunks)} chunks"
    )

    return final_chunks

