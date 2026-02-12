"""
Enterprise Query Handler for RAG System
Provides error handling, logging, and audit trails for business-critical applications
"""

import logging
import json
import os
from datetime import datetime
from typing import Dict, List, Optional
from pathlib import Path
import argparse

from langchain_chroma import Chroma
from langchain_core.prompts import ChatPromptTemplate
from langchain_ollama import OllamaLLM
from get_embedding_function import get_embedding_function

# Configure logging for audit trails
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s',
    handlers=[
        logging.FileHandler('rag_enterprise.log'),
        logging.StreamHandler()
    ]
)
logger = logging.getLogger(__name__)

CHROMA_PATH = "chroma"
AUDIT_LOG_PATH = "audit_logs"
QUERY_TIMEOUT_SECONDS = 60

PROMPT_TEMPLATE = """
Answer the question based only on the following context.

IMPORTANT INSTRUCTIONS FOR READING THE CONTEXT:
1. The context may come from scanned/OCR'd PDF documents. Minor character errors
   are possible (e.g., "fe)" or "ie)" might actually be "0", "|" in numbers is
   a scanning artifact). Use your best judgement to interpret such errors.
2. Markdown tables enclosed in [TABLE] and [/TABLE] tags represent structured data:
   - The first row is the header with column names
   - Each subsequent row contains data values aligned to those columns
   - Use column headers and row values to answer questions about specific data
3. Key-value pairs may appear as **Label**: Value — use these for specific facts
   like dates, names, amounts, and identifiers.
4. The same data may appear in both flowing text AND a structured table — prefer
   the structured table version when both are available.

Context:

{context}

---

Answer the question based on the above context: {question}
"""


class EnterpriseRAGQueryHandler:
    """Enterprise-grade RAG query handler with audit logging and error handling"""
    
    def __init__(self, chroma_path: str = CHROMA_PATH, timeout: int = QUERY_TIMEOUT_SECONDS):
        self.chroma_path = chroma_path
        self.timeout = timeout
        self._ensure_audit_log_dir()
        logger.info(f"EnterpriseRAGQueryHandler initialized with chroma_path={chroma_path}")
        
    def _ensure_audit_log_dir(self):
        """Ensure audit log directory exists"""
        Path(AUDIT_LOG_PATH).mkdir(exist_ok=True)
        
    def query_with_audit(self, 
                        query_text: str, 
                        user_id: Optional[str] = None,
                        department: Optional[str] = None) -> Dict:
        """
        Execute RAG query with comprehensive audit logging
        
        Args:
            query_text: The user's question
            user_id: Identifier of requesting user (for audit trail)
            department: Department/business unit (for audit trail)
            
        Returns:
            Dict with response, sources, confidence, and audit metadata
        """
        audit_entry = {
            "timestamp": datetime.now().isoformat(),
            "user_id": user_id,
            "department": department,
            "query": query_text,
            "status": "started"
        }
        
        try:
            logger.info(f"Query received from user={user_id}, dept={department}: {query_text[:100]}...")
            
            # Check if chroma database exists
            if not os.path.exists(self.chroma_path):
                logger.warning(f"Vector database not found at {self.chroma_path}. Checking for documents to populate...")
                
                # Check if data folder has PDFs
                data_path = Path("data")
                pdf_files = list(data_path.glob("*.pdf")) if data_path.exists() else []
                
                if pdf_files:
                    logger.info(f"Found {len(pdf_files)} PDF files. Attempting auto-initialization...")
                    return {
                        "response": f"Vector database not initialized. Found {len(pdf_files)} PDF file(s) ready to index. Please click 'Update Database' in System Control > Actions to initialize the knowledge base.",
                        "sources": [],
                        "confidence": 0,
                        "status": "database_not_initialized",
                        "user_id": user_id,
                        "department": department
                    }
                else:
                    logger.warning("No PDF files found in data folder either.")
                    return {
                        "response": "Vector database not initialized and no documents found. Please upload PDF files in System Control > Actions, then click 'Update Database' to initialize the knowledge base.",
                        "sources": [],
                        "confidence": 0,
                        "status": "no_database_no_documents",
                        "user_id": user_id,
                        "department": department
                    }
            
            # Prepare database
            embedding_function = get_embedding_function()
            db = Chroma(persist_directory=self.chroma_path, embedding_function=embedding_function)
            
            # Search with error handling
            results = db.similarity_search_with_score(query_text, k=5)
            
            if not results:
                logger.warning(f"No relevant documents found for query: {query_text}")
                audit_entry["status"] = "no_results"
                self._write_audit_log(audit_entry)
                return {
                    "response": "No relevant documents found in the knowledge base.",
                    "sources": [],
                    "confidence": 0.0,
                    "error": "NO_RESULTS"
                }
            
            # Aggregate context
            context_text = "\n\n---\n\n".join([doc.page_content for doc, _score in results])
            prompt_template = ChatPromptTemplate.from_template(PROMPT_TEMPLATE)
            prompt = prompt_template.format(context=context_text, question=query_text)
            
            # Query LLM
            model = OllamaLLM(model="mistral")
            response_text = model.invoke(prompt)
            
            # Extract source metadata
            sources = [doc.metadata.get("id", "unknown") for doc, _score in results]
            scores = [float(_score) for doc, _score in results]
            avg_confidence = 1 - (sum(scores) / len(scores)) if scores else 0
            
            # Prepare audit entry
            audit_entry["status"] = "success"
            audit_entry["response_length"] = len(response_text)
            audit_entry["sources_count"] = len(sources)
            audit_entry["confidence"] = round(avg_confidence, 3)
            
            logger.info(f"Query successful: sources={len(sources)}, confidence={avg_confidence:.3f}")
            
            result = {
                "response": response_text,
                "sources": sources,
                "confidence": avg_confidence,
                "query_id": self._generate_query_id(),
                "timestamp": datetime.now().isoformat()
            }
            
        except Exception as e:
            audit_entry["status"] = "error"
            audit_entry["error"] = str(e)
            logger.error(f"Query failed: {str(e)}", exc_info=True)
            
            result = {
                "response": None,
                "error": str(e),
                "status": "error"
            }
        
        finally:
            # Release resources
            try:
                if 'db' in locals():
                    del db
            except:
                pass
                
            # Write audit log
            self._write_audit_log(audit_entry)
        
        return result
    
    def _write_audit_log(self, entry: Dict):
        """Write audit log entry to file"""
        log_file = Path(AUDIT_LOG_PATH) / f"audit_{datetime.now().strftime('%Y%m%d')}.jsonl"
        try:
            with open(log_file, 'a') as f:
                f.write(json.dumps(entry) + '\n')
        except Exception as e:
            logger.error(f"Failed to write audit log: {e}")
    
    @staticmethod
    def _generate_query_id() -> str:
        """Generate unique query identifier"""
        return f"Q-{datetime.now().strftime('%Y%m%d%H%M%S')}-{os.urandom(4).hex()}"


def main():
    parser = argparse.ArgumentParser(description="Enterprise RAG Query Handler")
    parser.add_argument("query_text", type=str, help="The query text.")
    parser.add_argument("--user-id", type=str, default="anonymous", help="User identifier for audit trail")
    parser.add_argument("--department", type=str, help="Department/business unit")
    args = parser.parse_args()
    
    handler = EnterpriseRAGQueryHandler()
    result = handler.query_with_audit(
        query_text=args.query_text,
        user_id=args.user_id,
        department=args.department
    )
    
    # Format output
    if result.get("status") == "error":
        print(f"❌ Error: {result['error']}")
        print(f"Query ID: {result.get('query_id', 'N/A')}")
    else:
        print(f"Response: {result['response']}")
        print(f"\nSources: {result['sources']}")
        print(f"Confidence: {result['confidence']:.1%}")
        print(f"Query ID: {result['query_id']}")


if __name__ == "__main__":
    main()
