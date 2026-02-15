import argparse
import os
import shutil
from langchain_core.documents import Document
from get_embedding_function import get_embedding_function
from langchain_community.vectorstores import Chroma
from advanced_pdf_loader import AdvancedPDFDirectoryLoader


CHROMA_PATH = "chroma"
DATA_PATH = "data"


def main():
    # Check if the database should be cleared (using the --reset flag).
    # Check if the database should be cleared (using the --reset flag).
    parser = argparse.ArgumentParser()
    parser.add_argument("--reset", action="store_true", help="Reset the database.")
    args = parser.parse_args()
    if args.reset:
        print("[*] Clearing Database")
        clear_database()

    # Create (or update) the data store using advanced loader.
    documents = load_documents()
    chunks = split_documents(documents)
    add_to_chroma(chunks)


def load_documents():
    """Load documents using advanced PDF loader with table extraction (images disabled)."""
    print("[*] Loading documents with advanced extraction (tables only)...")
    loader = AdvancedPDFDirectoryLoader(DATA_PATH)
    return loader.load()


def split_documents(documents: list[Document]):
    """Apply table-aware splitting (tables stay atomic, text is chunked)."""
    from advanced_pdf_loader import table_aware_split
    print(f"[*] Applying table-aware chunking to {len(documents)} documents...")
    chunks = table_aware_split(documents)
    print(f"   -> {len(chunks)} chunks created")
    return chunks


def add_to_chroma(chunks: list[Document]):
    # Load the existing database.
    db = Chroma(
        persist_directory=CHROMA_PATH, embedding_function=get_embedding_function()
    )

    # Calculate Page IDs.
    chunks_with_ids = calculate_chunk_ids(chunks)

    # Add or Update the documents.
    existing_items = db.get(include=[])  # IDs are always included by default
    existing_ids = set(existing_items["ids"])
    print(f"Number of existing documents in DB: {len(existing_ids)}")

    # Only add documents that don't exist in the DB.
    new_chunks = []
    for chunk in chunks_with_ids:
        if chunk.metadata["id"] not in existing_ids:
            new_chunks.append(chunk)

    if len(new_chunks):
        print(f"[+] Adding new documents: {len(new_chunks)}")
        new_chunk_ids = [chunk.metadata["id"] for chunk in new_chunks]

        # Add in batches to handle potential embedding errors gracefully
        BATCH_SIZE = 100
        added = 0
        skipped = 0
        for i in range(0, len(new_chunks), BATCH_SIZE):
            batch = new_chunks[i:i + BATCH_SIZE]
            batch_ids = new_chunk_ids[i:i + BATCH_SIZE]
            try:
                db.add_documents(batch, ids=batch_ids)
                added += len(batch)
            except Exception as e:
                # If batch fails, try one-by-one to skip only the problematic chunks
                print(f"[!] Batch {i//BATCH_SIZE + 1} failed ({e}), retrying individually...")
                for doc, doc_id in zip(batch, batch_ids):
                    try:
                        db.add_documents([doc], ids=[doc_id])
                        added += 1
                    except Exception:
                        skipped += 1

        print(f"[OK] Added {added} documents, skipped {skipped} (too large for embedding)")


def calculate_chunk_ids(chunks):
    # This will create IDs like "data/monopoly.pdf:6:2"
    # Page Source : Page Number : Chunk Index

    last_page_id = None
    current_chunk_index = 0

    for chunk in chunks:
        source = chunk.metadata.get("source")
        page = chunk.metadata.get("page")
        doc_type = chunk.metadata.get("type", "text")
        current_page_id = f"{source}:{page}:{doc_type}"

        # If the page ID is the same as the last one, increment the index.
        if current_page_id == last_page_id:
            current_chunk_index += 1
        else:
            current_chunk_index = 0

        # Calculate the chunk ID.
        chunk_id = f"{current_page_id}:{current_chunk_index}"
        last_page_id = current_page_id

        # Add it to the page meta-data.
        chunk.metadata["id"] = chunk_id

    return chunks


def clear_database():
    if os.path.exists(CHROMA_PATH):
        shutil.rmtree(CHROMA_PATH)


if __name__ == "__main__":
    main()
