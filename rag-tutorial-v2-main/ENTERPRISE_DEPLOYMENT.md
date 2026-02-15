# Enterprise RAG System - Deployment & Operations Guide

## Overview
This document provides comprehensive guidance for deploying and operating the RAG system in production environments including enterprises, businesses, and accounting firms.

## System Architecture

```
┌─────────────────────────────────────────┐
│     Enterprise Applications             │
│  (Accounting, Audit, Compliance Tools)  │
└────────────────────┬────────────────────┘
                     │
        ┌────────────┴────────────┐
        │                         │
   ┌────▼─────────┐      ┌────────▼──────┐
   │Query Handler │      │Populate DB    │
   │(with audit)  │      │(with logging) │
   └────┬─────────┘      └────────┬──────┘
        │                         │
        └────────────┬────────────┘
                     │
        ┌────────────▼────────────┐
        │    ChromaDB (SQLite)    │
        │   Vector Database       │
        └────────────┬────────────┘
                     │
        ┌────────────▼────────────┐
        │  Ollama (Local LLM)     │
        │  • mistral              │
        │  • nomic-embed-text     │
        └────────────────────────┘
```

## Use Cases for Enterprises

### 1. Accounting Firms
- **Document Analysis**: Audit reports, tax documents, financial statements
- **Compliance Review**: Regulatory documentation, policy compliance
- **Query Examples**:
  - "What are the audit findings in this Q3 report?"
  - "Extract all compliance issues from the client file"
  - "Summarize tax implications from the documents"

### 2. Businesses
- **Knowledge Base**: Internal policies, procedures, SOPs
- **Training Material**: Employee onboarding, certification prep
- **Query Examples**:
  - "What's our contract template for vendor agreements?"
  - "How do we handle employee escalations?"
  - "Find all clauses related to data privacy"

### 3. Legal/Compliance
- **Document Discovery**: Extract relevant information from large document sets
- **Risk Assessment**: Identify compliance gaps and exposures
- **Query Examples**:
  - "List all data retention policies"
  - "Find liability clauses in all contracts"
  - "What are GDPR-related requirements in our documentation?"

## Deployment Instructions

### Prerequisites
- **Server**: Linux/Windows with 4GB+ RAM, 10GB+ disk space
- **Python**: 3.10 or higher
- **Ollama**: Latest version (download from ollama.com)
- **Network**: Internet access for initial model pulls

### Step 1: Server Setup

```bash
# 1. Clone repository
git clone <repo-url>
cd rag-tutorial-v2-main

# 2. Create Python virtual environment
python -m venv venv

# Activate (Linux/Mac)
source venv/bin/activate

# Activate (Windows)
venv\Scripts\activate

# 3. Install dependencies
pip install -r requirements.txt

# 4. Create required directories
mkdir -p data chroma audit_logs
```

### Step 2: Install & Configure Ollama

```bash
# Download from ollama.com and install

# Pull required models
ollama pull mistral
ollama pull nomic-embed-text

# Start Ollama service (runs on http://localhost:11434)
ollama serve
```

### Step 3: Prepare Documents

```bash
# Place PDF files in data/ directory
# Examples:
# - data/financial_statements.pdf
# - data/compliance_manual.pdf
# - data/audit_procedures.pdf

# Populate database
python enterprise_populate_database.py

# Validate without populating
python enterprise_populate_database.py --validate

# Reset database (clear existing)
python enterprise_populate_database.py --reset
```

### Step 4: Configure for Production

Create `.env` file:
```ini
# .env
OLLAMA_HOST=http://localhost:11434
CHROMA_PATH=chroma
DATA_PATH=data
LOG_LEVEL=INFO
MAX_QUERY_TIMEOUT=60
AUDIT_LOG_PATH=audit_logs
```

### Step 5: Start Service

```bash
# Terminal 1: Start Ollama
ollama serve

# Terminal 2: Start query service
python enterprise_query_handler.py "Your question" --user-id "user123" --department "Audit"
```

## Production Operations

### Database Management

```bash
# Add new documents
python enterprise_populate_database.py

# Reset and reload all documents
python enterprise_populate_database.py --reset

# Validate data before population
python enterprise_populate_database.py --validate
```

### Query Operations

```bash
# Basic query
python enterprise_query_handler.py "What are the audit findings?"

# Query with audit trail
python enterprise_query_handler.py "Financial summary" \
  --user-id "analyst_john" \
  --department "Audit"
```

### Monitoring & Logging

```bash
# Check audit logs
tail -f audit_logs/audit_20260206.jsonl

# Monitor database logs
tail -f database_population.log

# View query logs
tail -f rag_enterprise.log
```

### Troubleshooting

#### Issue: "No relevant documents found"
**Solution**:
- Verify PDFs are in `data/` folder
- Run: `python enterprise_populate_database.py --validate`
- Check file sizes (very small files may not extract properly)

#### Issue: Ollama connection error
**Solution**:
- Verify Ollama is running: `ollama serve`
- Check port 11434 is accessible
- Restart Ollama service

#### Issue: ChromaDB locked/permission error
**Solution**:
- Ensure no other processes are accessing the database
- Check folder permissions on `chroma/` directory
- Delete `chroma/` and repopulate if corrupted

#### Issue: Memory error during query
**Solution**:
- Reduce `CHUNK_SIZE` in enterprise_populate_database.py
- Increase server RAM
- Process documents in batches

## Security & Compliance

### Audit Trail
All queries are logged to `audit_logs/audit_YYYYMMDD.jsonl`:
```json
{
  "timestamp": "2026-02-06T10:30:00",
  "user_id": "analyst_john",
  "department": "Audit",
  "query": "What are the findings?",
  "status": "success",
  "confidence": 0.89,
  "sources_count": 5
}
```

### Data Privacy
- All processing is local (no cloud dependencies)
- No data leaves the server
- Audit logs can be archived separately
- ChromaDB stored in encrypted directories (if needed)

### Access Control (Recommended)
Add authentication layer:
```python
# Modify enterprise_query_handler.py
def authenticate_user(user_id: str, api_key: str) -> bool:
    # Implement authentication logic
    pass
```

### Encryption
For sensitive environments:
```bash
# Encrypt audit logs
gpg --symmetric audit_logs/audit_20260206.jsonl

# Encrypt database
luks encrypt chroma/
```

## Scaling & Performance

### Single Server (Small)
- 4GB RAM, SSD storage
- Max ~1000 documents
- Response time: 5-15 seconds

### Multi-Server (Large)
- Load balancer → multiple query servers
- Shared ChromaDB (network mount or distributed DB)
- Dedicated Ollama inference servers

### Performance Tuning
```python
# Reduce chunk size for faster queries
CHUNK_SIZE = 400  # Instead of 800
CHUNK_OVERLAP = 40  # Instead of 80

# Increase number of search results
k=10  # Instead of 5 (slower but more comprehensive)
```

## Backup & Recovery

```bash
# Backup database
tar -czf backup_chroma_$(date +%Y%m%d).tar.gz chroma/

# Backup audit logs
tar -czf backup_audit_logs_$(date +%Y%m%d).tar.gz audit_logs/

# Restore from backup
tar -xzf backup_chroma_20260206.tar.gz
```

## Testing

```bash
# Run integration tests (requires Ollama + sample data)
pytest test_rag.py -v --tb=short

# Run unit tests only
pytest test_rag.py::test_monopoly_rules -v
```

## Support & Maintenance

### Daily Tasks
- Monitor audit logs for errors
- Verify Ollama process is running
- Check disk space for logs/database

### Weekly Tasks
- Review query performance metrics
- Backup audit logs and database
- Check for model updates

### Monthly Tasks
- Review user access patterns
- Update documentation
- Performance optimization review
- Security audit

## Cost Analysis

| Component | Cost | Notes |
|-----------|------|-------|
| Server (4GB RAM) | Varies | On-premise or cloud |
| Ollama (OSS) | Free | Self-hosted LLM |
| ChromaDB (OSS) | Free | Local vector DB |
| Storage (10GB) | Minimal | ~$1-2/month |
| Maintenance | 10 hrs/mo | Monitoring, backup, updates |

## Contact & Support

For issues or questions:
1. Check logs: `tail -f rag_enterprise.log`
2. Verify system status
3. Review troubleshooting section above
4. Contact DevOps/IT team for infrastructure issues
