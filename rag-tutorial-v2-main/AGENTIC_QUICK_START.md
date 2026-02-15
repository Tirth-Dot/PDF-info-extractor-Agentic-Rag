# Quick Reference: Agentic RAG Features

## What's New? 🚀

Your RAG system now has **agentic intelligence** with memory and planning!

### Features at a Glance

| Feature | Benefit | Use Case |
|---------|---------|----------|
| **Memory** | Learns from previous queries | Better follow-up responses |
| **Planning** | Creates execution strategies | Complex multi-step questions |
| **Context** | Understands document relationships | Comparative analysis |
| **Tools** | Specialized analysis for different query types | Better answer quality |
| **Confidence** | Scores answer reliability | Know when to trust results |

---

## Quick Start (3 Steps)

### Step 1: Validate System
```bash
python validate_agentic_system.py
```

### Step 2: Try Interactive Mode
```bash
python agentic_rag_cli.py --mode interactive
```

### Step 3: Ask Questions!
```
You: What is the main topic?
[Agentic RAG thinks...planning...retrieving...]
```

---

## Common Commands

### CLI Mode
```bash
# Interactive conversation
python agentic_rag_cli.py --mode interactive

# Batch processing
python agentic_rag_cli.py --mode batch --queries "Q1" "Q2" "Q3"

# Benchmark testing
python agentic_rag_cli.py --mode benchmark --count 10
```

### Web Interface
```bash
# Start server
python app_agentic.py

# Visit http://localhost:5000
```

### Check Memory
```
In interactive mode:
  memory    → Show conversation stats
  insights  → Show learned patterns
  clear     → Clear all memory
```

---

## API Examples

### Query with Planning
```bash
curl -X POST http://localhost:5000/api/query \
  -H "Content-Type: application/json" \
  -d '{
    "question": "What are the main topics?",
    "user_id": "user1",
    "use_memory": true,
    "verbose": true
  }'
```

### View Memory Stats
```bash
curl http://localhost:5000/api/memory-stats
```

### Clear Conversation
```bash
curl -X POST http://localhost:5000/api/clear-memory
```

---

## Understanding the Output

### Response Structure
```json
{
  "response": "The answer to your question...",
  "sources": ["doc1", "doc2"],
  "confidence": 0.92,
  "documents_retrieved": 5,
  
  "plan_used": {
    "query_type": "summarization",
    "tools": ["search", "summarize"],
    "complexity": "high"
  },
  
  "memory_stats": {
    "total_turns": 3,
    "queries": 2,
    "avg_docs_per_response": 4.5
  }
}
```

### What Each Field Means

- **response** - The actual answer
- **sources** - Which documents were used
- **confidence** - How confident (0-1) the system is
- **documents_retrieved** - Number of docs analyzed
- **query_type** - What kind of question detected
- **tools** - Which analysis tools were used
- **complexity** - Simple or complex reasoning needed
- **memory_stats** - Learning progress stats

---

## Performance Tips

### For Faster Responses
1. Reuse related queries (memory helps!)
2. Use CLI for real-time feedback
3. Enable document caching (auto-enabled)

### For Better Accuracy
1. Use complete questions (not single words)
2. Let memory accumulate (more context = better results)
3. Ask follow-up questions (system improves)

### For Complex Analysis
1. Break into steps if needed
2. Use "Compare X and Y" for comparisons
3. Use "Summarize" for condensed results

---

## Query Types & Tools Used

| Query Type | Tools Used | Best For |
|------------|-----------|----------|
| Summarization | SEARCH, SUMMARIZE | Getting overview |
| Comparison | SEARCH, COMPARE, ANALYZE | Finding differences |
| Explanation | SEARCH, EXPLAIN | Understanding concepts |
| Enumeration | SEARCH, LIST | Listing items |
| Search | SEARCH | Basic retrieval |
| General | SEARCH, ANALYZE | Anything else |

---

## Troubleshooting Quick Tips

### "No documents found"
→ Run: `POST /api/populate` to index PDFs

### "Response is slow"
→ Clear cache: `POST /api/clear-memory`

### "Ollama error"
→ Start Ollama: `ollama serve`

### "Memory not working"
→ Check: `GET /api/memory-stats`

---

## Python Integration

```python
from agentic_query_handler import AgenticRAGQueryHandler

# Initialize
handler = AgenticRAGQueryHandler(enable_memory=True)

# Query with planning
result = handler.query_with_planning(
    query_text="What are the main findings?",
    user_id="my_user",
    use_memory=True,
    verbose=True
)

# Use result
print(f"Answer: {result['response']}")
print(f"Confidence: {result['confidence']:.2%}")
print(f"Tools used: {result['plan_used']['tools']}")

# Check memory
insights = handler.get_conversation_insights()
print(f"Memory stats: {insights['conversation_summary']}")
```

---

## File Structure

```
rag-tutorial-v2-main/
├── memory_manager.py              ← Conversation memory
├── agentic_query_handler.py        ← Main agentic engine
├── tool_agent.py                   ← Analysis tools
├── agentic_rag_cli.py              ← CLI interface
├── app_agentic.py                  ← Web interface
├── validate_agentic_system.py      ← System check
├── AGENTIC_RAG_GUIDE.md            ← Full documentation
│
├── (original files)
├── app.py                          ← Original web UI
├── query_data.py                   ← Original CLI
├── config.py                       ← Configuration
│
└── (data)
    ├── chroma/                     ← Vector database
    ├── data/                       ← Your PDFs
    ├── memory/                     ← Conversation history
    └── logs/                       ← System logs
```

---

## What's Different?

### Before (Basic RAG)
```
User Question
    → Retrieve Documents
    → Generate Answer
Done
```

### After (Agentic RAG)
```
User Question
    ↓
Analyze Intent (What type of question?)
    ↓
Create Plan (Which tools? How many results?)
    ↓
Check Memory (Any similar past queries?)
    ↓
Retrieve & Analyze Documents
    ↓
Apply Specialized Tools
    ↓
Generate Answer with Context
    ↓
Save to Memory for Learning
Done
```

---

## Key Benefits

✅ **Smarter** - Understands question intent  
✅ **Faster** - Caches and recalls patterns  
✅ **Relevant** - Uses conversation context  
✅ **Transparent** - Shows reasoning steps  
✅ **Learning** - Improves with use  

---

## Need Help?

- **Quick issues**: See Troubleshooting above
- **How-to questions**: Check AGENTIC_RAG_GUIDE.md
- **Full docs**: See README.md
- **Code examples**: Look in validate_agentic_system.py

---

## Next Steps

1. ✅ Run: `python validate_agentic_system.py`
2. ✅ Try: `python agentic_rag_cli.py --mode interactive`
3. ✅ Explore: Type `memory` to see learning in action
4. ✅ Web UI: Run `python app_agentic.py` for dashboard

**Ready? Let's go! 🚀**

