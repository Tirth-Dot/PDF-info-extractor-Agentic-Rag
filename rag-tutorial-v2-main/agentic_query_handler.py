"""
Agentic RAG Query Handler with Planning and Tool Orchestration
Provides intelligent query handling with reasoning, planning, and adaptive retrieval
"""

import logging
import json
from datetime import datetime
from typing import Dict, List, Optional, Tuple, Any
from enum import Enum
from dataclasses import dataclass

from langchain_chroma import Chroma
from langchain_core.prompts import ChatPromptTemplate
try:
    from langchain_ollama import OllamaLLM
except ImportError:
    from langchain_community.llms import Ollama as OllamaLLM

from get_embedding_function import get_embedding_function
from memory_manager import ConversationMemory, ContextManager, QueryAnalyzer
from config import Config

logger = logging.getLogger(__name__)


class ToolType(Enum):
    """Available agent tools"""
    SEARCH = "search"
    SUMMARIZE = "summarize"
    COMPARE = "compare"
    LIST = "list"
    ANALYZE = "analyze"
    EXPLAIN = "explain"


@dataclass
class AgentPlan:
    """Represents an agent's plan for handling a query"""
    query: str
    query_type: str
    reasoning: List[str]
    tools_to_use: List[ToolType]
    search_params: Dict
    expected_complexity: str
    steps: List[str]


class AgenticRAGQueryHandler:
    """
    Agentic RAG system with planning, memory, and adaptive retrieval
    Handles complex queries through multi-step planning and tool orchestration
    """
    
    def __init__(self, 
                 chroma_path: str = "chroma",
                 timeout: int = 60,
                 enable_memory: bool = True):
        """Initialize agentic RAG handler"""
        self.chroma_path = chroma_path
        self.timeout = timeout
        
        # Initialize core components
        self.embedding_function = get_embedding_function()
        self.llm = OllamaLLM(model=Config.LLM_MODEL, temperature=0.3, num_ctx=Config.OLLAMA_NUM_CTX)
        self.planning_llm = OllamaLLM(model=Config.LLM_MODEL, temperature=0.1, num_ctx=Config.OLLAMA_NUM_CTX)
        
        # Initialize memory and context
        self.enable_memory = enable_memory
        self.memory = ConversationMemory() if enable_memory else None
        self.context_manager = ContextManager()
        
        logger.info("AgenticRAGQueryHandler initialized with memory support")
        
    def query_with_planning(self, 
                           query_text: str,
                           user_id: str = "user",
                           use_memory: bool = True,
                           verbose: bool = False) -> Dict:
        """
        Execute query with planning, reasoning, and memory
        
        Args:
            query_text: User's question
            user_id: User identifier
            use_memory: Whether to use conversation memory
            verbose: Whether to return reasoning steps
            
        Returns:
            Dict with response, sources, reasoning, and metadata
        """
        try:
            # Store query in memory
            if self.enable_memory:
                turn_id = self.memory.add_query(query_text, user_id)
            else:
                turn_id = None
            
            # Analyze query intent
            intent = QueryAnalyzer.extract_intent(query_text)
            logger.info(f"Query intent: {intent}")
            
            # Create plan for handling query
            plan = self._create_plan(query_text, intent)
            if verbose:
                logger.info(f"Execution plan: {plan}")
            
            # Check for similar past interactions
            relevant_history = []
            if self.enable_memory and use_memory:
                relevant_history = self.memory.get_relevant_history(query_text, max_results=2)
            
            # Execute plan
            result = self._execute_plan(plan, query_text, relevant_history, verbose)
            
            # Store response and reasoning in memory
            if self.enable_memory:
                self.memory.add_response(result["response"], result["sources"], turn_id)
                self.memory.add_reasoning(plan.reasoning, turn_id)
                result["memory_stats"] = self.memory.get_conversation_summary()
            
            result["turn_id"] = turn_id
            result["user_id"] = user_id
            result["timestamp"] = datetime.now().isoformat()
            result["plan_used"] = {
                "query_type": plan.query_type,
                "tools": [t.value for t in plan.tools_to_use],
                "complexity": plan.expected_complexity
            }
            
            return result
            
        except Exception as e:
            logger.error(f"Error in agentic query: {str(e)}", exc_info=True)
            return {
                "status": "error",
                "error": str(e),
                "response": "An error occurred while processing your query.",
                "sources": []
            }
    
    def _create_plan(self, query_text: str, intent: Dict) -> AgentPlan:
        """Create a plan for handling the query"""
        query_type = intent["query_type"]
        keywords = intent["keywords"]
        
        # Determine which tools to use based on query type
        tools_map = {
            "summarization": [ToolType.SEARCH, ToolType.SUMMARIZE],
            "comparison": [ToolType.SEARCH, ToolType.COMPARE, ToolType.ANALYZE],
            "explanation": [ToolType.SEARCH, ToolType.EXPLAIN],
            "enumeration": [ToolType.SEARCH, ToolType.LIST],
            "search": [ToolType.SEARCH],
            "general": [ToolType.SEARCH, ToolType.ANALYZE]
        }
        
        tools = tools_map.get(query_type, [ToolType.SEARCH])
        
        # Build reasoning steps
        reasoning_steps = [
            f"Detected query type: {query_type}",
            f"Identified keywords: {', '.join(keywords)}",
            f"Planning to use tools: {', '.join([t.value for t in tools])}",
            f"Query complexity: {intent['complexity']}"
        ]
        
        # Determine search parameters
        search_params = {
            "k": 5 if query_type in ["comparison"] else 3,
            "filters": {"keywords": keywords},
            "threshold": 0.3 if intent['complexity'] == "low" else 0.5
        }
        
        # Build execution steps
        steps = [
            f"Step 1: Retrieve relevant documents using keywords: {', '.join(keywords)}",
        ]
        
        if ToolType.SUMMARIZE in tools:
            steps.append("Step 2: Summarize key findings from documents")
        if ToolType.COMPARE in tools:
            steps.append("Step 2: Compare and contrast key concepts")
        if ToolType.EXPLAIN in tools:
            steps.append("Step 2: Provide detailed explanation")
        
        steps.append("Step 3: Generate answer based on analysis")
        
        return AgentPlan(
            query=query_text,
            query_type=query_type,
            reasoning=reasoning_steps,
            tools_to_use=tools,
            search_params=search_params,
            expected_complexity=intent['complexity'],
            steps=steps
        )
    
    def _execute_plan(self, plan: AgentPlan, query_text: str, 
                      relevant_history: List[Dict], verbose: bool = False) -> Dict:
        """Execute the query plan"""
        
        # Step 1: Retrieve documents
        documents, scores = self._retrieve_documents(
            query_text,
            k=plan.search_params["k"]
        )
        
        if not documents:
            logger.warning(f"No documents retrieved for query: {query_text}")
            return {
                "response": "No relevant documents found in the knowledge base.",
                "sources": [],
                "confidence": 0,
                "documents_Retrieved": 0
            }
        
        # Cache retrieved documents
        if self.enable_memory:
            self.memory.cache_retrieved_documents(
                query_text,
                [{"id": d.metadata.get("id"), "content": d.page_content[:200]} for d in documents],
                0.0
            )
        
        # Step 2: Generate context enhanced prompt
        context = self._build_enhanced_context(documents, relevant_history, plan)
        
        # Step 3: Generate response with planning awareness
        response = self._generate_response_with_planning(
            query_text,
            context,
            plan,
            verbose
        )
        
        # Step 4: Extract sources
        sources = [doc.metadata.get("id") for doc in documents]
        
        # Calculate confidence
        confidence = float(scores[0]) if scores else 0.5
        
        return {
            "response": response,
            "sources": sources,
            "confidence": confidence,
            "documents_retrieved": len(documents),
            "query_type": plan.query_type,
            "execution_steps": plan.steps if verbose else []
        }
    
    def _retrieve_documents(self, query_text: str, k: int = 5) -> Tuple[List, List]:
        """Retrieve documents with optional caching"""
        
        # Check memory cache first
        if self.enable_memory:
            cached = self.memory.get_cached_documents(query_text)
            if cached:
                # Return cached documents (reconstruct with scores)
                return cached, [0.8] * len(cached)
        
        # Retrieve from ChromaDB
        try:
            db = Chroma(
                persist_directory=self.chroma_path,
                embedding_function=self.embedding_function
            )
            
            results = db.similarity_search_with_score(query_text, k=k)
            documents = [doc for doc, _ in results]
            scores = [score for _, score in results]
            
            # Update context manager
            for doc in documents:
                doc_id = doc.metadata.get("id", "unknown")
                self.context_manager.add_document_context(
                    doc_id,
                    doc.metadata,
                    doc.page_content[:200]
                )
                self.context_manager.update_access_count(doc_id)
            
            return documents, scores
            
        except Exception as e:
            logger.error(f"Error retrieving documents: {e}")
            return [], []
    
    def _build_enhanced_context(self, documents: List, 
                                relevant_history: List[Dict],
                                plan: AgentPlan) -> str:
        """Build context-enhanced prompt with conversation history"""
        
        # Organize documents by relevance
        context_parts = []
        
        # Add previous relevant interactions if available
        if relevant_history:
            context_parts.append("=== RELATED PREVIOUS QUERIES ===")
            for history_item in relevant_history:
                if history_item["type"] == "query":
                    context_parts.append(f"Similar query: {history_item['content']}")
            context_parts.append("")
        
        # Add retrieved documents
        context_parts.append("=== RELEVANT DOCUMENTS ===")
        for i, doc in enumerate(documents, 1):
            doc_id = doc.metadata.get("id", f"Document {i}")
            content = doc.page_content[:400]
            context_parts.append(f"\n[{doc_id}]\n{content}...")
        
        context_parts.append("\n=== QUERY TYPE ===")
        context_parts.append(f"This is a {plan.query_type} query")
        
        return "\n".join(context_parts)
    
    def _generate_response_with_planning(self, query_text: str, context: str,
                                         plan: AgentPlan, verbose: bool = False) -> str:
        """Generate response with plan-aware prompting"""
        
        prompt_template = """
Based on the context and query type provided, answer the question thoroughly and accurately.

CONVERSATION CONTEXT:
{context}

QUERY TYPE: {query_type}
User Question: {question}

Provide a well-structured response that:
1. Directly answers the question
2. Uses specific examples from the documents
3. Maintains factual accuracy
4. Organizes information clearly

RESPONSE:
"""
        
        prompt = ChatPromptTemplate.from_template(prompt_template)
        formatted_prompt = prompt.format(
            context=context,
            query_type=plan.query_type,
            question=query_text
        )
        
        try:
            response = self.llm.invoke(formatted_prompt)
            return response
        except Exception as e:
            logger.error(f"Error generating response: {e}")
            return f"Error generating response: {str(e)}"
    
    def get_conversation_insights(self) -> Dict:
        """Get insights from conversation history"""
        if not self.enable_memory:
            return {"message": "Memory not enabled"}
        
        return {
            "conversation_summary": self.memory.get_conversation_summary(),
            "context_summary": self.context_manager.get_active_context_summary(),
            "memory_status": "active"
        }
