# AI Coding Agent Instructions - RAG System

## Project Overview
This is a **Retrieval-Augmented Generation (RAG) system** for enterprise document analysis using local LLMs. It processes PDFs, creates embeddings, and answers questions based on document content.

**Key Technologies:**
- **LangChain**: Document processing and LLM orchestration
- **ChromaDB**: Vector database for embeddings persistence (local SQLite)
- **Ollama**: Local LLM inference (models: `mistral`, `nomic-embed-text`)
- **PyPDF**: PDF document loading

## Architecture & Data Flow

### Component Breakdown

1. **Document Loading** (`populate_database.py`)
   - Loads PDFs from `data/` directory using `PyPDFDirectoryLoader`
   - Splits documents into chunks (800 chars, 80 char overlap)
   - Calculates unique chunk IDs: `{source}:{page}:{chunk_index}`
   - Stores in ChromaDB with deduplication logic

2. **Embedding Function** (`get_embedding_function.py`)
   - Uses `OllamaEmbeddings` with `nomic-embed-text` model
   - Currently has unused AWS Bedrock code (commented out)
   - Returns standardized embedding function for consistency

3. **Query Processing** (`query_data.py`)
   - Similarity search on embeddings (k=5 results)
   - Context aggregation with `---` separators
   - LLM prompt with context constraint: "Answer based ONLY on context"
   - Returns formatted response with sources

4. **Testing** (`test_rag.py`)
   - Integration tests comparing expected vs. actual responses
   - Uses Ollama's `mistral` model for evaluation
   - REQUIRES: Ollama running locally + sample PDFs in `data/`

### Critical Patterns

- **Chunk ID Strategy**: Enables document updates without re-processing entire PDFs
- **Persistence**: ChromaDB stores in `chroma/` directory (survives restarts)
- **Deduplication**: Chunks compared by ID before insertion
- **Context Limitation**: Ensures LLM doesn't hallucinate beyond provided context

## Development Workflows

### Setup & Running

```bash
# 1. Activate environment
.\Ragvenv\Scripts\activate

# 2. Ensure Ollama models exist
ollama pull mistral
ollama pull nomic-embed-text

# 3. Populate database (first run)
python populate_database.py

# 4. Add new docs without clearing
python populate_database.py

# 5. Query system
python query_data.py "Your question here"

# 6. Run tests (requires Ollama running)
pytest test_rag.py -v
```

### Common Issues & Fixes

- **Tests timeout**: Ollama not running locally
- **"No PDFs found"**: Missing `data/` folder or empty
- **Embedding errors**: `nomic-embed-text` model not pulled
- **ChromaDB locked**: Running multiple instances simultaneously

## Enterprise Enhancements Needed

This codebase requires hardening for production:

1. **Error Handling**: No try-catch blocks, LLM timeouts unhandled
2. **Audit Logging**: No logging of queries, responses, or data changes
3. **Access Control**: No authentication/authorization layer
4. **Monitoring**: No metrics, performance tracking
5. **Configuration**: Hardcoded paths, model names in code
6. **Testing**: No unit tests, integration tests timeout without Ollama
7. **Documentation**: No metadata about PDF sources, versions

## Key Files

- `populate_database.py` - Document ingestion pipeline
- `query_data.py` - Query interface & response formatting
- `get_embedding_function.py` - Embedding provider abstraction
- `chroma/` - Vector database storage
- `data/` - PDF documents folder

## Import Guidelines

- Use `langchain_community` for document loaders
- Use `langchain_ollama` for local model integration
- Avoid mixing Bedrock (AWS) with Ollama implementations
