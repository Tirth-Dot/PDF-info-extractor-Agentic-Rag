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

from langchain_core.prompts import ChatPromptTemplate
try:
    from langchain_ollama import OllamaLLM
except ImportError:
    from langchain_community.llms import Ollama as OllamaLLM

from get_embedding_function import get_embedding_function
from hybrid_retriever import HybridRetriever
from config import Config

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
You are an expert financial data analyst. Answer the question using the following context as your primary evidence.

IMPORTANT RULES:
1. The context may contain tables in Markdown format and structured "Header: Value" data.
2. Pay VERY close attention to ALL tables - extract exact numbers and compare values.
3. **Financial Terminology & Synonyms (CRITICAL):**
   - **"Sales" IS EXACTLY THE SAME AS "Revenue", "Turnover", "Gross Income", "Income from Operations", or "Total Income".**
   - **"EBITDA" IS EXACTLY THE SAME AS "Operating Profit", "Profit Before Tax", "PBDIT".**
   - **"Employees" IS EXACTLY THE SAME AS "Headcount", "Staff", "Workforce", "Personnel".**
   - **DO NOT say "assuming Revenue is Sales". ACKNOLWEDGE THEM AS IDENTICAL.**
4. **Logic & Calculation:**
   - **If "EBITDA" is NOT explicitly stated, YOU MUST CALCULATE IT:**
     - EBITDA = Operating Profit + Depreciation + Amortization
     - EBITDA = Net Income + Interest + Taxes + Depreciation + Amortization
   - **If exact numbers are missing, ESTIMATE based on available data and state "Estimated".**
5. **Comparison & Reasoning:**
   - **Think Step-by-Step:** First, identify the relevant companies and data points. Then, perform any necessary calculations. Finally, compare the values.
   - **NEVER REFUSE TO ANSWER.** If data is missing for one company, compare the ones you HAVE data for.

Context:
{context}

---

Question: {question}

**FORMAT YOUR RESPONSE EXACTLY AS FOLLOWS:**

### Executive Summary
[Direct, concise answer to the question in 1-2 sentences. State the winner/conclusion clearly.]

### Key Data
| Entity | Value | Source/Calculation Note |
|--------|-------|-------------------------|
| [Company A] | [Value] | [e.g., Explicitly stated / Calculated: Op Profit + D&A] |
| [Company B] | [Value] | [e.g., Explicitly stated / Estimated] |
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
            
            # Search using hybrid retriever (semantic + keyword)
            retriever = HybridRetriever(chroma_path=self.chroma_path, k=Config.NUM_SEARCH_RESULTS)
            results = retriever.retrieve(query_text)
            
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
            model = OllamaLLM(model=Config.LLM_MODEL, temperature=0.1, num_ctx=Config.OLLAMA_NUM_CTX)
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
                if 'retriever' in locals():
                    retriever.close()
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
