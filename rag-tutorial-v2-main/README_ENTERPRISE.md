# RAG Enterprise System - Professional Document Analysis Platform

## Executive Summary

The **RAG Enterprise System** is a production-ready document retrieval and analysis platform designed for enterprises, accounting firms, and businesses. It provides:

- **Document Intelligence**: Automatically extract and analyze information from PDFs
- **Audit Trail Compliance**: Complete logging for regulatory compliance
- **Local Processing**: All data stays on-premise (no cloud dependency)
- **Easy Integration**: Simple Python APIs for enterprise applications
- **Scalable Architecture**: From single server to distributed deployments

## Quick Start

### 1. Installation

```bash
# Clone and setup
git clone <repository-url>
cd rag-tutorial-v2-main
python -m venv venv
source venv/bin/activate  # or .venv\Scripts\activate on Windows

# Install dependencies
pip install -r requirements.txt

# Install Ollama (download from ollama.com)
# Then pull models:
ollama pull mistral
ollama pull nomic-embed-text
```

### 2. Prepare Your Documents

```bash
# Place PDF files in data/ directory
mkdir data
cp your_documents/*.pdf data/
```

### 3. Populate Database

```bash
# Standard populate
python enterprise_populate_database.py

# With reset (clear existing)
python enterprise_populate_database.py --reset

# Validate before processing
python enterprise_populate_database.py --validate
```

### 4. Query Documents

```bash
# Simple query
python enterprise_query_handler.py "What are the key findings?"

# With audit trail
python enterprise_query_handler.py "Financial analysis" \
  --user-id "analyst_john" \
  --department "Audit"
```

## Use Cases

### Accounting & Audit Firms
- **Financial Analysis**: Analyze quarterly/annual reports
- **Tax Compliance**: Extract tax-related information
- **Audit Documentation**: Reference internal procedures and standards
- **Client Communications**: Prepare summaries and reports

Example:
```bash
python enterprise_query_handler.py \
  "List all audit findings and their impact on the financial statements" \
  --user-id "senior_auditor" \
  --department "Audit"
```

### Law & Compliance
- **Contract Analysis**: Extract key clauses and obligations
- **Compliance Review**: Identify regulatory requirements
- **Risk Assessment**: Uncover potential legal exposures

Example:
```bash
python enterprise_query_handler.py \
  "What are our data protection obligations under this agreement?" \
  --user-id "compliance_officer" \
  --department "Legal"
```

### Business Operations
- **Policy Management**: Centralized policy search and retrieval
- **Employee Training**: Knowledge base for onboarding
- **Procedure Reference**: Quick access to SOPs

Example:
```bash
python enterprise_query_handler.py \
  "What is our escalation procedure for customer complaints?" \
  --user-id "manager_sarah" \
  --department "Operations"
```

## Enterprise Features

### ✅ Audit Logging
- Every query logged with timestamp, user, department
- Automatic audit trail generation
- JSON-formatted logs for analysis

### ✅ Error Handling
- Graceful error recovery
- Comprehensive error logging
- User-friendly error messages

### ✅ Configuration Management
- Environment variable support
- Centralized configuration
- Development/Staging/Production modes

### ✅ Monitoring
- Query performance metrics
- Database statistics
- System health checks

### ✅ Security
- Local processing (no external APIs)
- User identification tracking
- Department-level organization
- Encrypted log support

## Architecture

```
┌─ Enterprise Systems ─┐
│  • CRM, ERP, Finance │
└──────────┬───────────┘
           │
    ┌──────▼──────┐
    │   Query     │
    │  Handler    │◄── Audit Trail
    └──────┬──────┘
           │
    ┌──────▼──────┐
    │  ChromaDB   │
    │  Database   │
    └──────┬──────┘
           │
    ┌──────▼──────┐
    │   Ollama    │
    │  LLM Models │
    └─────────────┘
```

## File Structure

```
rag-tutorial-v2-main/
├── enterprise_query_handler.py     # Query interface with audit
├── enterprise_populate_database.py # Document ingestion
├── get_embedding_function.py       # Embedding models
├── config.py                       # Configuration management
├── test_enterprise.py              # Comprehensive tests
├── ENTERPRISE_DEPLOYMENT.md        # Operations guide
├── .github/
│   └── copilot-instructions.md    # AI agent guide
├── data/                          # Your documents here
├── chroma/                        # Vector database
└── audit_logs/                    # Query audit trails
```

## Key Differences from Original

| Feature | Original | Enterprise |
|---------|----------|-----------|
| Error Handling | Basic | Comprehensive |
| Logging | Simple | Audit Trail |
| Configuration | Hardcoded | Environment-based |
| User Tracking | None | Full Tracking |
| Documentation | Basic | Enterprise Guide |
| Testing | Simple | Comprehensive |
| Production Ready | No | Yes |

## Performance Characteristics

| Metric | Value | Notes |
|--------|-------|-------|
| Query Response Time | 5-15 seconds | Depends on document size |
| Database Size | ~100 documents | ~500MB ChromaDB |
| Memory Usage | 2-4 GB | Ollama + Python |
| Concurrent Users | Single | Can be scaled with deployment |
| Audit Log Size | ~1KB/query | Daily rotation recommended |

## Configuration

Edit `.env` or set environment variables:

```ini
# Database
CHROMA_PATH=chroma
DATA_PATH=data

# Ollama
OLLAMA_HOST=http://localhost:11434
EMBEDDING_MODEL=nomic-embed-text
LLM_MODEL=mistral

# Logging
LOG_LEVEL=INFO
AUDIT_LOG_PATH=audit_logs

# Processing
CHUNK_SIZE=800
CHUNK_OVERLAP=80
NUM_SEARCH_RESULTS=5

# Deployment
ENVIRONMENT=production
ENABLE_AUDIT_TRAIL=true
```

## Deployment Options

### Option 1: Single Server (Small Organization)
```bash
# Minimal setup
# 4GB RAM, 20GB disk
# 1-5 concurrent users
```

### Option 2: Dedicated Server (Medium Organization)
```bash
# Optimized setup
# 8-16GB RAM, 100GB disk
# 10-50 concurrent users
# Automated backups
```

### Option 3: High Availability (Enterprise)
```bash
# Load balancer
# Multiple query servers
# Shared database
# Distributed Ollama
# Centralized logging
```

## Operations

### Daily Checks
```bash
# Monitor logs
tail -f rag_enterprise.log
tail -f audit_logs/audit_$(date +%Y%m%d).jsonl

# Verify Ollama is running
curl http://localhost:11434/api/tags
```

### Weekly Maintenance
```bash
# Backup database
tar -czf backup_chroma_$(date +%Y%m%d).tar.gz chroma/

# Backup audit logs
tar -czf backup_audit_$(date +%Y%m%d).tar.gz audit_logs/

# Check disk usage
du -sh chroma/ audit_logs/
```

### Monthly Reviews
```bash
# Analyze query patterns
python scripts/analyze_queries.py

# Performance report
python scripts/performance_report.py

# Security audit
python scripts/security_audit.py
```

## Troubleshooting

### Problem: "Connection refused" to Ollama
```bash
# Start Ollama
ollama serve

# Verify it's running
curl http://localhost:11434/api/tags
```

### Problem: "No PDFs found"
```bash
# Check data directory
ls -la data/

# Verify PDF files
file data/*.pdf
```

### Problem: ChromaDB errors
```bash
# Reset database
rm -rf chroma/

# Repopulate
python enterprise_populate_database.py --reset
```

### Problem: Memory exhaustion
```bash
# Reduce chunk size in config.py
CHUNK_SIZE = 400  # from 800

# Restart services
```

## Support & Contact

- **Documentation**: See `ENTERPRISE_DEPLOYMENT.md`
- **Configuration**: Edit `config.py` or set `.env`
- **Issues**: Check `rag_enterprise.log` and `audit_logs/`
- **Testing**: Run `pytest test_enterprise.py -v`

## License & Security

- ✅ All processing is local (no cloud)
- ✅ Open-source components
- ✅ Audit-compliant logging
- ✅ Data privacy by design

## Next Steps

1. **Install & Test**: Follow "Quick Start" above
2. **Add Documents**: Place PDFs in `data/` folder
3. **Review Logs**: Check audit trail generation
4. **Deploy**: Follow `ENTERPRISE_DEPLOYMENT.md`
5. **Integrate**: Use Python APIs in your applications
6. **Monitor**: Track queries and performance

---

**RAG Enterprise System v1.0**  
Built for professional organizations requiring secure, auditable document analysis.
