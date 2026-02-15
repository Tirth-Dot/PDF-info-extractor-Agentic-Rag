"""
Enterprise Database Population Handler
Adds error handling, validation, and batch processing for production environments.
Uses Advanced PDF Loader for structured table extraction and image captioning.
"""

import argparse
import os
import shutil
import logging
from pathlib import Path
from typing import List, Dict
from datetime import datetime

from langchain_core.documents import Document
from get_embedding_function import get_embedding_function
from langchain_community.vectorstores import Chroma
from advanced_pdf_loader import AdvancedPDFDirectoryLoader, table_aware_split

# Configure logging
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s',
    handlers=[
        logging.FileHandler('database_population.log'),
        logging.StreamHandler()
    ]
)
logger = logging.getLogger(__name__)

CHROMA_PATH = "chroma"
DATA_PATH = "data"
CHUNK_SIZE = 800
CHUNK_OVERLAP = 80


class EnterpriseDatabasePopulator:
    """Enterprise-grade database population with validation and error handling"""
    
    def __init__(self, data_path: str = DATA_PATH, chroma_path: str = CHROMA_PATH):
        self.data_path = data_path
        self.chroma_path = chroma_path
        self.stats = {
            "documents_loaded": 0,
            "documents_failed": 0,
            "chunks_created": 0,
            "chunks_added": 0,
            "chunks_skipped": 0,
            "timestamp": datetime.now().isoformat()
        }
        
    def populate(self, reset: bool = False, validate_only: bool = False) -> Dict:
        """
        Populate or update the database
        
        Args:
            reset: Clear existing database first
            validate_only: Validate data without populating
            
        Returns:
            Statistics dictionary
        """
        try:
            logger.info(f"Starting database population: reset={reset}, validate_only={validate_only}")
            
            # Validate data directory
            if not self._validate_data_directory():
                return self.stats
            
            # Reset if requested
            if reset:
                self._clear_database()
            
            # Load documents
            documents = self._load_documents_safe()
            if not documents:
                logger.warning("No documents loaded")
                return self.stats
            
            self.stats["documents_loaded"] = len(documents)
            
            if validate_only:
                logger.info(f"Validation complete: {len(documents)} documents ready")
                return self.stats
            
            # Split documents
            chunks = self._split_documents(documents)
            self.stats["chunks_created"] = len(chunks)
            logger.info(f"Created {len(chunks)} chunks from {len(documents)} documents")
            
            # Add to ChromaDB
            self._add_to_chroma(chunks)
            
            logger.info(f"Database population complete. Stats: {self.stats}")
            return self.stats
            
        except Exception as e:
            logger.error(f"Database population failed: {e}", exc_info=True)
            self.stats["error"] = str(e)
            return self.stats
    
    def _validate_data_directory(self) -> bool:
        """Validate data directory exists and contains PDFs"""
        data_path = Path(self.data_path)
        
        if not data_path.exists():
            logger.error(f"Data directory not found: {self.data_path}")
            Path(self.data_path).mkdir(parents=True, exist_ok=True)
            logger.info(f"Created empty data directory: {self.data_path}")
            return False
        
        pdf_files = list(data_path.glob("*.pdf"))
        if not pdf_files:
            logger.warning(f"No PDF files found in {self.data_path}")
            return False
        
        logger.info(f"Found {len(pdf_files)} PDF files to process")
        return True
    
    def _load_documents_safe(self) -> List[Document]:
        """Load documents with advanced extraction (tables only)"""
        try:
            loader = AdvancedPDFDirectoryLoader(self.data_path)
            documents = loader.load()
            logger.info(f"Successfully loaded {len(documents)} documents (with table extraction)")
            return documents
        except Exception as e:
            logger.error(f"Failed to load documents: {e}", exc_info=True)
            return []
    
    def _split_documents(self, documents: List[Document]) -> List[Document]:
        """Apply table-aware splitting (tables/images stay atomic, text is chunked)"""
        chunks = table_aware_split(documents)
        logger.info(f"Table-aware split into {len(chunks)} chunks")
        return chunks
    
    def _add_to_chroma(self, chunks: List[Document]) -> None:
        """Add chunks to ChromaDB with deduplication"""
        try:
            db = Chroma(
                persist_directory=self.chroma_path,
                embedding_function=get_embedding_function()
            )
            
            chunks_with_ids = self._calculate_chunk_ids(chunks)
            existing_items = db.get(include=[])
            existing_ids = set(existing_items["ids"]) if existing_items.get("ids") else set()
            
            logger.info(f"Existing documents in DB: {len(existing_ids)}")
            
            new_chunks = [chunk for chunk in chunks_with_ids 
                         if chunk.metadata["id"] not in existing_ids]
            
            self.stats["chunks_skipped"] = len(chunks) - len(new_chunks)
            
            if new_chunks:
                new_chunk_ids = [chunk.metadata["id"] for chunk in new_chunks]
                
                # Add in batches to handle potential embedding errors gracefully
                BATCH_SIZE = 100
                for i in range(0, len(new_chunks), BATCH_SIZE):
                    batch = new_chunks[i:i + BATCH_SIZE]
                    batch_ids = new_chunk_ids[i:i + BATCH_SIZE]
                    try:
                        db.add_documents(batch, ids=batch_ids)
                        # Only increment if successful, as individual retries will add to stats
                        # Reset chunks_added for this method call to accurately reflect new additions
                        if i == 0: self.stats["chunks_added"] = 0 
                        self.stats["chunks_added"] += len(batch)
                    except Exception as e:
                        logger.warning(f"Batch {i//BATCH_SIZE + 1} failed ({e}), retrying individually...")
                        # Retry individually to skip only problematic chunks
                        for doc, doc_id in zip(batch, batch_ids):
                            try:
                                db.add_documents([doc], ids=[doc_id])
                                self.stats["chunks_added"] += 1
                            except Exception as inner_e:
                                logger.warning(f"Skipped oversized chunk {doc_id}: {inner_e}")
                                self.stats["chunks_skipped"] += 1
                                
                logger.info(f"Added {self.stats['chunks_added']} new documents to ChromaDB")
            else:
                logger.info("All chunks already exist in database")
                
        except Exception as e:
            logger.error(f"Failed to add chunks to ChromaDB: {e}", exc_info=True)
            raise
    
    def _calculate_chunk_ids(self, chunks: List[Document]) -> List[Document]:
        """Calculate unique chunk IDs"""
        last_page_id = None
        current_chunk_index = 0
        
        for chunk in chunks:
            source = chunk.metadata.get("source", "unknown")
            page = chunk.metadata.get("page", 0)
            current_page_id = f"{source}:{page}"
            
            if current_page_id == last_page_id:
                current_chunk_index += 1
            else:
                current_chunk_index = 0
            
            chunk_id = f"{current_page_id}:{current_chunk_index}"
            last_page_id = current_page_id
            chunk.metadata["id"] = chunk_id
        
        return chunks
    
    def _clear_database(self) -> None:
        """Clear existing database"""
        chroma_path = Path(self.chroma_path)
        if chroma_path.exists():
            import gc
            import time
            for i in range(5):
                try:
                    if i > 0:
                        gc.collect()
                        time.sleep(1)
                    shutil.rmtree(chroma_path)
                    logger.info("Cleared existing database")
                    return
                except PermissionError:
                    if i == 4:
                        logger.error(f"Failed to delete {chroma_path} after 5 attempts")
                        raise
                    logger.warning(f"Permission denied deleting {chroma_path}, retrying...")
                except Exception as e:
                    logger.error(f"Error deleting {chroma_path}: {e}")
                    raise
    
    def export_stats(self) -> Dict:
        """Export population statistics"""
        return self.stats.copy()


def main():
    parser = argparse.ArgumentParser(description="Enterprise Database Populator")
    parser.add_argument("--reset", action="store_true", help="Clear existing database")
    parser.add_argument("--validate", action="store_true", help="Validate without populating")
    parser.add_argument("--data-path", default=DATA_PATH, help="Path to data directory")
    args = parser.parse_args()
    
    populator = EnterpriseDatabasePopulator(data_path=args.data_path)
    stats = populator.populate(reset=args.reset, validate_only=args.validate)
    
    # Print summary
    print("\n" + "="*50)
    print("DATABASE POPULATION SUMMARY")
    print("="*50)
    for key, value in stats.items():
        if key != "error":
            print(f"{key}: {value}")
    if "error" in stats:
        print(f"ERROR: {stats['error']}")
    print("="*50 + "\n")


if __name__ == "__main__":
    main()
