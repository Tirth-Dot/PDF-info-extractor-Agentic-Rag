"""
CLI interface for Agentic RAG system
Test and interact with the agentic RAG system from command line
"""

import argparse
import logging
import json
from datetime import datetime
from pathlib import Path

from agentic_query_handler import AgenticRAGQueryHandler
from tool_agent import ToolAgent

# Configure logging
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
)
logger = logging.getLogger(__name__)


class AgenticRAGCLI:
    """Command line interface for agentic RAG"""
    
    def __init__(self):
        """Initialize CLI"""
        self.handler = AgenticRAGQueryHandler(enable_memory=True)
        self.tool_agent = ToolAgent()
        self.session_id = datetime.now().strftime("%Y%m%d_%H%M%S")
        
    def interactive_mode(self):
        """Run interactive query mode"""
        print("\n" + "="*60)
        print("AGENTIC RAG SYSTEM - Interactive Mode")
        print("="*60)
        print("Commands:")
        print("  - Type your question and press Enter to query")
        print("  - Type 'memory' to see conversation memory stats")
        print("  - Type 'insights' to see conversation insights")
        print("  - Type 'clear' to clear conversation history")
        print("  - Type 'exit' to quit")
        print("="*60 + "\n")
        
        turn = 0
        while True:
            try:
                user_input = input("You: ").strip()
                
                if not user_input:
                    continue
                
                if user_input.lower() == "exit":
                    print("\nGoodbye!")
                    break
                
                if user_input.lower() == "memory":
                    self._show_memory_stats()
                    continue
                
                if user_input.lower() == "insights":
                    self._show_insights()
                    continue
                
                if user_input.lower() == "clear":
                    self.handler.memory.clear()
                    print("✓ Conversation history cleared")
                    continue
                
                # Process query
                turn += 1
                print(f"\n[Agentic RAG Processing Query #{turn}...]")
                result = self.handler.query_with_planning(
                    user_input,
                    user_id="cli_user",
                    verbose=False
                )
                
                self._display_result(result, turn)
                
            except KeyboardInterrupt:
                print("\n\nGoodbye!")
                break
            except Exception as e:
                logger.error(f"Error in interactive mode: {e}")
                print(f"Error: {str(e)}")
    
    def batch_query_mode(self, queries: list):
        """Process multiple queries in sequence"""
        print("\n" + "="*60)
        print("AGENTIC RAG SYSTEM - Batch Mode")
        print(f"Processing {len(queries)} queries...")
        print("="*60 + "\n")
        
        results = []
        for i, query in enumerate(queries, 1):
            print(f"\n[{i}/{len(queries)}] Processing: {query[:60]}...")
            
            result = self.handler.query_with_planning(
                query,
                user_id="batch_user",
                verbose=True
            )
            
            results.append({
                "query_num": i,
                "query": query,
                "result": result
            })
            
            self._display_result(result, i)
        
        return results
    
    def benchmark_mode(self, num_queries: int = 5):
        """Benchmark the agentic system with sample queries"""
        print("\n" + "="*60)
        print("AGENTIC RAG SYSTEM - Benchmark Mode")
        print(f"Running {num_queries} benchmark queries...")
        print("="*60 + "\n")
        
        sample_queries = [
            "What are the main topics covered?",
            "Summarize the key findings",
            "What are the differences between X and Y?",
            "How does the system work?",
            "List all important concepts"
        ][:num_queries]
        
        return self.batch_query_mode(sample_queries)
    
    def _display_result(self, result: dict, turn_num: int):
        """Display query result in formatted way"""
        print(f"\n{'─'*60}")
        print(f"Turn #{turn_num} Results")
        print(f"{'─'*60}")
        
        print(f"\n📝 Response:\n{result.get('response', 'No response')}\n")
        
        sources = result.get('sources', [])
        if sources:
            print(f"📚 Sources ({len(sources)}):")
            for src in sources[:3]:
                print(f"   - {src}")
            if len(sources) > 3:
                print(f"   ... and {len(sources)-3} more")
        
        print(f"\n📊 Query Analysis:")
        plan = result.get('plan_used', {})
        print(f"   - Type: {plan.get('query_type', 'N/A')}")
        print(f"   - Tools: {', '.join(plan.get('tools', []))}")
        print(f"   - Complexity: {plan.get('complexity', 'N/A')}")
        print(f"   - Documents Retrieved: {result.get('documents_retrieved', 0)}")
        print(f"   - Confidence: {result.get('confidence', 0):.2%}")
        
        if 'memory_stats' in result:
            mem = result['memory_stats']
            print(f"\n💾 Memory Stats:")
            print(f"   - Total Turns: {mem.get('total_turns', 0)}")
            print(f"   - Total Queries: {mem.get('queries', 0)}")
            print(f"   - Avg Docs/Response: {mem.get('avg_docs_per_response', 0):.1f}")
        
        print(f"\n{'─'*60}\n")
    
    def _show_memory_stats(self):
        """Display memory statistics"""
        if not self.handler.enable_memory:
            print("Memory not enabled")
            return
        
        stats = self.handler.memory.get_conversation_summary()
        print(f"\n📊 Conversation Memory Stats:")
        print(f"   - Total Turns: {stats['total_turns']}")
        print(f"   - Queries: {stats['queries']}")
        print(f"   - Responses: {stats['responses']}")
        print(f"   - Documents Referenced: {stats['total_documents_referenced']}")
        print(f"   - Avg Docs/Response: {stats['avg_docs_per_response']:.1f}\n")
    
    def _show_insights(self):
        """Display conversation insights"""
        insights = self.handler.get_conversation_insights()
        
        print(f"\n🧠 Conversation Insights:")
        if "memory_status" in insights:
            print(f"   - Status: {insights['memory_status']}")
        if "conversation_summary" in insights:
            print(f"   - Summary: {json.dumps(insights['conversation_summary'], indent=2)}")


def main():
    parser = argparse.ArgumentParser(description="Agentic RAG System CLI")
    parser.add_argument("--mode", choices=["interactive", "batch", "benchmark"], 
                       default="interactive",
                       help="Mode to run: interactive, batch, or benchmark")
    parser.add_argument("--queries", nargs="+", 
                       help="Queries to process (for batch mode)")
    parser.add_argument("--count", type=int, default=5,
                       help="Number of benchmark queries to run")
    
    args = parser.parse_args()
    
    cli = AgenticRAGCLI()
    
    if args.mode == "interactive":
        cli.interactive_mode()
    elif args.mode == "batch":
        if not args.queries:
            print("Error: --queries required for batch mode")
            return
        cli.batch_query_mode(args.queries)
    elif args.mode == "benchmark":
        cli.benchmark_mode(args.count)


if __name__ == "__main__":
    main()
