"""
Conversation Memory Management Module
Maintains conversation history, context, and enables multi-turn interactions
"""

import json
import logging
from datetime import datetime
from pathlib import Path
from typing import Dict, List, Optional, Tuple
from collections import deque

logger = logging.getLogger(__name__)


class ConversationMemory:
    """Manages conversation history with context awareness"""
    
    def __init__(self, max_turns: int = 20, memory_file: Optional[str] = None):
        """
        Initialize conversation memory
        
        Args:
            max_turns: Maximum number of conversation turns to keep
            memory_file: Optional file path to persist memory
        """
        self.max_turns = max_turns
        self.memory_file = memory_file or "memory/conversation_memory.jsonl"
        self.conversation_history: deque = deque(maxlen=max_turns)
        self.context_cache: Dict = {}
        self.retrieved_documents: Dict = {}
        Path(self.memory_file).parent.mkdir(exist_ok=True, parents=True)
        self._load_memory()
        
    def add_query(self, query: str, user_id: str = "user", metadata: Optional[Dict] = None) -> str:
        """Add user query to memory"""
        turn_id = f"turn_{datetime.now().isoformat()}"
        entry = {
            "turn_id": turn_id,
            "timestamp": datetime.now().isoformat(),
            "type": "query",
            "user_id": user_id,
            "content": query,
            "metadata": metadata or {}
        }
        self.conversation_history.append(entry)
        self._persist_entry(entry)
        return turn_id
    
    def add_response(self, response: str, sources: List[str] = None, turn_id: Optional[str] = None):
        """Add agent response to memory with source tracking"""
        entry = {
            "turn_id": turn_id or f"turn_{datetime.now().isoformat()}",
            "timestamp": datetime.now().isoformat(),
            "type": "response",
            "content": response,
            "sources": sources or [],
            "document_references": len(sources) if sources else 0
        }
        self.conversation_history.append(entry)
        self._persist_entry(entry)
        
    def add_reasoning(self, reasoning_steps: List[str], turn_id: Optional[str] = None):
        """Store agent reasoning steps for transparency"""
        entry = {
            "turn_id": turn_id or f"turn_{datetime.now().isoformat()}",
            "timestamp": datetime.now().isoformat(),
            "type": "reasoning",
            "steps": reasoning_steps,
            "step_count": len(reasoning_steps)
        }
        self.conversation_history.append(entry)
        self._persist_entry(entry)
    
    def get_context_window(self, num_turns: int = 5) -> str:
        """Get recent conversation context for awareness"""
        turns = list(self.conversation_history)[-num_turns:]
        context = ""
        for turn in turns:
            if turn["type"] == "query":
                context += f"\nUser: {turn['content']}"
            elif turn["type"] == "response":
                context += f"\nAssistant: {turn['content'][:500]}..."
        return context
    
    def get_relevant_history(self, query: str, max_results: int = 3) -> List[Dict]:
        """Retrieve similar past queries/responses using keyword matching"""
        results = []
        query_lower = query.lower()
        query_words = set(query_lower.split())
        
        for turn in list(self.conversation_history)[-20:]:
            if turn["type"] in ["query", "response"]:
                content_lower = turn["content"].lower()
                matching_words = len(query_words & set(content_lower.split()))
                relevance = matching_words / len(query_words) if query_words else 0
                
                if relevance > 0.3:  # At least 30% word overlap
                    results.append({
                        "turn": turn,
                        "relevance": relevance
                    })
        
        # Sort by relevance and return top results
        results.sort(key=lambda x: x["relevance"], reverse=True)
        return [r["turn"] for r in results[:max_results]]
    
    def cache_retrieved_documents(self, query: str, documents: List[Dict], retrieval_time: float):
        """Cache retrieved documents for this query"""
        cache_key = query.lower().strip()
        self.retrieved_documents[cache_key] = {
            "documents": documents,
            "retrieval_time": retrieval_time,
            "cached_at": datetime.now().isoformat(),
            "doc_count": len(documents)
        }
    
    def get_cached_documents(self, query: str, max_age_seconds: int = 300) -> Optional[List[Dict]]:
        """Get cached documents if available and fresh"""
        cache_key = query.lower().strip()
        if cache_key not in self.retrieved_documents:
            return None
        
        cache_entry = self.retrieved_documents[cache_key]
        cached_at = datetime.fromisoformat(cache_entry["cached_at"])
        age = (datetime.now() - cached_at).total_seconds()
        
        if age < max_age_seconds:
            logger.info(f"Using cached documents for query (age: {age:.1f}s)")
            return cache_entry["documents"]
        
        return None
    
    def get_conversation_summary(self) -> Dict:
        """Get summary statistics of the conversation"""
        total_turns = len(self.conversation_history)
        queries = sum(1 for t in self.conversation_history if t["type"] == "query")
        responses = sum(1 for t in self.conversation_history if t["type"] == "response")
        total_docs_referenced = sum(
            t.get("document_references", 0) 
            for t in self.conversation_history 
            if t["type"] == "response"
        )
        
        return {
            "total_turns": total_turns,
            "queries": queries,
            "responses": responses,
            "total_documents_referenced": total_docs_referenced,
            "avg_docs_per_response": total_docs_referenced / max(responses, 1)
        }
    
    def _persist_entry(self, entry: Dict):
        """Persist conversation entry to file"""
        try:
            with open(self.memory_file, 'a') as f:
                f.write(json.dumps(entry) + '\n')
        except Exception as e:
            logger.error(f"Error persisting memory entry: {e}")
    
    def _load_memory(self):
        """Load conversation history from file"""
        try:
            if Path(self.memory_file).exists():
                with open(self.memory_file, 'r') as f:
                    for line in f:
                        if line.strip():
                            entry = json.loads(line)
                            self.conversation_history.append(entry)
                logger.info(f"Loaded {len(self.conversation_history)} conversation turns")
        except Exception as e:
            logger.error(f"Error loading memory: {e}")
    
    def clear(self):
        """Clear conversation history"""
        self.conversation_history.clear()
        self.context_cache.clear()
        logger.info("Conversation memory cleared")


class ContextManager:
    """Manages document and conversation context for better retrieval"""
    
    def __init__(self):
        self.active_documents: Dict[str, Dict] = {}
        self.document_relationships: Dict[str, List[str]] = {}
        self.topic_hierarchy: Dict[str, List[str]] = {}
        
    def add_document_context(self, doc_id: str, metadata: Dict, content_summary: str):
        """Add document to active context"""
        self.active_documents[doc_id] = {
            "metadata": metadata,
            "summary": content_summary,
            "added_at": datetime.now().isoformat(),
            "access_count": 0
        }
    
    def link_documents(self, doc_id1: str, doc_id2: str):
        """Create relationship between documents"""
        if doc_id1 not in self.document_relationships:
            self.document_relationships[doc_id1] = []
        self.document_relationships[doc_id1].append(doc_id2)
    
    def get_related_documents(self, doc_id: str) -> List[str]:
        """Get documents related to the given document"""
        return self.document_relationships.get(doc_id, [])
    
    def update_access_count(self, doc_id: str):
        """Track document access for relevance scoring"""
        if doc_id in self.active_documents:
            self.active_documents[doc_id]["access_count"] += 1
    
    def get_active_context_summary(self) -> Dict:
        """Get summary of active documents"""
        return {
            "active_documents": len(self.active_documents),
            "document_relationships": len(self.document_relationships),
            "most_accessed": sorted(
                self.active_documents.items(),
                key=lambda x: x[1]["access_count"],
                reverse=True
            )[:5]
        }
    
    def clear_context(self):
        """Clear active context"""
        self.active_documents.clear()
        self.document_relationships.clear()


class QueryAnalyzer:
    """Analyzes queries to extract intent and context"""
    
    @staticmethod
    def extract_keywords(query: str, num_keywords: int = 5) -> List[str]:
        """Extract important keywords from query"""
        # Remove common stopwords
        stopwords = {'the', 'a', 'an', 'is', 'are', 'was', 'were', 'be', 'been',
                     'in', 'on', 'at', 'to', 'for', 'of', 'and', 'or', 'but',
                     'what', 'how', 'why', 'which', 'where', 'when', 'who'}
        
        words = [w.lower() for w in query.split() if w.lower() not in stopwords and len(w) > 2]
        # Return most frequent/important words (simplified - order preserved)
        return words[:num_keywords]
    
    @staticmethod
    def detect_query_type(query: str) -> str:
        """Detect type of query"""
        query_lower = query.lower()
        
        if any(q in query_lower for q in ['summarize', 'summary', 'overview']):
            return "summarization"
        elif any(q in query_lower for q in ['compare', 'difference', 'vs', 'versus']):
            return "comparison"
        elif any(q in query_lower for q in ['how', 'what is', 'explain', 'define']):
            return "explanation"
        elif any(q in query_lower for q in ['list', 'what are', 'enumerate']):
            return "enumeration"
        elif any(q in query_lower for q in ['find', 'where', 'locate']):
            return "search"
        else:
            return "general"
    
    @staticmethod
    def extract_intent(query: str) -> Dict:
        """Extract user intent from query"""
        query_type = QueryAnalyzer.detect_query_type(query)
        keywords = QueryAnalyzer.extract_keywords(query)
        
        return {
            "query_type": query_type,
            "keywords": keywords,
            "needs_context": query_type in ["comparison", "summarization"],
            "needs_reasoning": query_type in ["explanation", "comparison"],
            "complexity": "high" if len(keywords) > 3 else "low"
        }
