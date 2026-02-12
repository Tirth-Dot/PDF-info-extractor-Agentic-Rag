"""
Example usage of Agentic RAG System
Demonstrates how to use the agentic features programmatically
"""

import logging
from datetime import datetime
from agentic_query_handler import AgenticRAGQueryHandler
from tool_agent import ToolAgent

# Configure logging
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
)
logger = logging.getLogger(__name__)


def example_basic_query():
    """Example 1: Basic query with memory"""
    print("\n" + "="*60)
    print("Example 1: Basic Query with Memory")
    print("="*60)
    
    # Initialize handler with memory enabled
    handler = AgenticRAGQueryHandler(enable_memory=True)
    
    # Simple query
    question = "What is the main topic covered in the documents?"
    print(f"\nQuestion: {question}")
    
    result = handler.query_with_planning(
        query_text=question,
        user_id="demo_user",
        use_memory=True,
        verbose=False
    )
    
    print(f"\nResponse: {result['response'][:200]}...")
    print(f"Confidence: {result['confidence']:.2%}")
    print(f"Documents Retrieved: {result['documents_retrieved']}")
    print(f"Query Type: {result['plan_used']['query_type']}")
    print(f"Tools Used: {', '.join(result['plan_used']['tools'])}")


def example_follow_up_questions():
    """Example 2: Follow-up questions using memory context"""
    print("\n" + "="*60)
    print("Example 2: Follow-up Questions with Memory Context")
    print("="*60)
    
    handler = AgenticRAGQueryHandler(enable_memory=True)
    
    questions = [
        "What are the key concepts?",
        "Can you elaborate on that?",
        "How does this relate to other topics?"
    ]
    
    for i, question in enumerate(questions, 1):
        print(f"\nQuestion {i}: {question}")
        
        result = handler.query_with_planning(
            query_text=question,
            user_id="demo_user",
            use_memory=True,
            verbose=False
        )
        
        print(f"→ Response: {result['response'][:150]}...")
        print(f"→ Docs Retrieved: {result['documents_retrieved']}")
    
    # Show memory learning
    insights = handler.get_conversation_insights()
    print(f"\n📊 Conversation Summary:")
    summary = insights['conversation_summary']
    print(f"  - Total Turns: {summary['total_turns']}")
    print(f"  - Queries: {summary['queries']}")
    print(f"  - Documents Referenced: {summary['total_documents_referenced']}")


def example_query_planning():
    """Example 3: Understanding query planning"""
    print("\n" + "="*60)
    print("Example 3: Query Planning & Intent Detection")
    print("="*60)
    
    handler = AgenticRAGQueryHandler(enable_memory=True)
    
    test_queries = {
        "Summarization": "Please summarize the main findings",
        "Comparison": "Compare and contrast the different approaches",
        "Explanation": "Explain how this concept works",
        "Enumeration": "List all the key points",
        "Search": "Find information about X"
    }
    
    print("\nDetecting query types and showing planning...\n")
    
    for query_type, question in test_queries.items():
        print(f"\n{query_type} Query: {question}")
        
        result = handler.query_with_planning(
            query_text=question,
            user_id="demo_user",
            verbose=True
        )
        
        plan = result['plan_used']
        print(f"  Detected Type: {plan['query_type']}")
        print(f"  Tools Selected: {', '.join(plan['tools'])}")
        print(f"  Complexity: {plan['complexity']}")
        print(f"  Documents Retrieved: {result['documents_retrieved']}")


def example_memory_statistics():
    """Example 4: Tracking memory and statistics"""
    print("\n" + "="*60)
    print("Example 4: Memory Statistics & Learning")
    print("="*60)
    
    handler = AgenticRAGQueryHandler(enable_memory=True)
    
    # Run multiple queries
    queries = [
        "What are the fundamentals?",
        "Expand on that",
        "What's another perspective?"
    ]
    
    print("\nRunning queries to build conversation memory...\n")
    
    for query in queries:
        handler.query_with_planning(
            query_text=query,
            user_id="demo_user",
            use_memory=True
        )
    
    # Get statistics
    print("📊 Memory Statistics:")
    summary = handler.memory.get_conversation_summary()
    print(f"  Total Conversation Turns: {summary['total_turns']}")
    print(f"  Total Queries: {summary['queries']}")
    print(f"  Total Responses: {summary['responses']}")
    print(f"  Total Documents Referenced: {summary['total_documents_referenced']}")
    print(f"  Average Docs Per Response: {summary['avg_docs_per_response']:.1f}")
    
    # Get context info
    print("\n📍 Context Manager Status:")
    context = handler.context_manager.get_active_context_summary()
    print(f"  Active Documents: {context['active_documents']}")
    print(f"  Document Relationships: {context['document_relationships']}")


def example_memory_awareness():
    """Example 5: Demonstrating memory-aware improvements"""
    print("\n" + "="*60)
    print("Example 5: Memory-Aware Query Improvements")
    print("="*60)
    
    handler = AgenticRAGQueryHandler(enable_memory=True)
    
    print("\n1️⃣  First query (cold start):")
    q1 = "What are the main topics?"
    result1 = handler.query_with_planning(q1, use_memory=True, verbose=False)
    print(f"   Query: {q1}")
    print(f"   Documents Retrieved: {result1['documents_retrieved']}")
    print(f"   Time: N/A (first query)")
    
    print("\n2️⃣  Similar follow-up query (with memory):")
    q2 = "Tell me more about those topics"
    result2 = handler.query_with_planning(q2, use_memory=True, verbose=False)
    print(f"   Query: {q2}")
    print(f"   Documents Retrieved: {result2['documents_retrieved']}")
    print(f"   Memory Used: Yes (recall similar past queries)")
    print(f"   ⚡ Improvement: Better context awareness!")


def example_tool_orchestration():
    """Example 6: Understanding tool orchestration"""
    print("\n" + "="*60)
    print("Example 6: Tool Orchestration for Specialized Queries")
    print("="*60)
    
    tool_agent = ToolAgent()
    
    print("\nAvailable Tools:")
    tools = [
        ("search", "Retrieve relevant documents"),
        ("summarize", "Condense multiple documents"),
        ("compare", "Find similarities and differences"),
        ("list", "Extract and enumerate items"),
        ("analyze", "Deep analysis and insights"),
        ("explain", "Detailed explanations with context"),
        ("semantic_clustering", "Group related documents"),
        ("extract_entities", "Find named entities"),
        ("cross_reference", "Link concepts across documents")
    ]
    
    for tool_name, description in tools:
        print(f"  • {tool_name:25} - {description}")
    
    print("\n" + "-"*60)
    print("How tools are selected based on query type:\n")
    
    selections = {
        "Summarization Query": ["search", "summarize"],
        "Comparison Query": ["search", "compare", "analyze"],
        "Explanation Query": ["search", "explain"],
        "Enumeration Query": ["search", "list"],
        "General Query": ["search", "analyze"]
    }
    
    for query_type, tools_used in selections.items():
        print(f"  {query_type:25} → {' + '.join(tools_used)}")


def example_error_handling():
    """Example 7: Error handling and graceful degradation"""
    print("\n" + "="*60)
    print("Example 7: Error Handling & Graceful Degradation")
    print("="*60)
    
    handler = AgenticRAGQueryHandler(enable_memory=False)  # No memory
    
    print("\nGraceful handling without memory:")
    
    # Query without memory
    result = handler.query_with_planning(
        query_text="Test query",
        use_memory=False,
        verbose=False
    )
    
    print(f"  Status: {result.get('status', 'success')}")
    print(f"  Memory: Disabled")
    print(f"  Response Quality: Standard (no context awareness)")
    
    print("\n✅ System continues to work even without memory")
    print("✅ All features are optional and independent")


def main():
    """Run all examples"""
    print("\n" + "="*70)
    print("Agentic RAG System - Complete Examples")
    print("="*70)
    
    examples = [
        ("Basic Query", example_basic_query),
        ("Follow-up Questions", example_follow_up_questions),
        ("Query Planning", example_query_planning),
        ("Memory Statistics", example_memory_statistics),
        ("Memory Awareness", example_memory_awareness),
        ("Tool Orchestration", example_tool_orchestration),
        ("Error Handling", example_error_handling),
    ]
    
    print("\nAvailable Examples:")
    for i, (name, _) in enumerate(examples, 1):
        print(f"  {i}. {name}")
    
    print("\nRunning all examples...\n")
    
    for name, example_func in examples:
        try:
            example_func()
        except Exception as e:
            logger.error(f"Error in {name}: {str(e)}", exc_info=True)
            print(f"\n⚠️  Error in {name}: {str(e)}")
    
    print("\n" + "="*70)
    print("Examples Complete!")
    print("="*70)
    print("\nFor more information, see:")
    print("  - AGENTIC_RAG_GUIDE.md - Full documentation")
    print("  - AGENTIC_QUICK_START.md - Quick reference")
    print("  - agentic_rag_cli.py - Command line interface")
    print("  - app_agentic.py - Web interface")


if __name__ == "__main__":
    main()
