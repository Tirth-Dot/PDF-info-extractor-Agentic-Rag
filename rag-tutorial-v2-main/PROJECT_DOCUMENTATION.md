# RAG Enterprise System - Complete Documentation

## 1. Project Overview

The **RAG Enterprise System** is a production-ready Document QA (Quality Assurance) and Analysis platform. It uses **Retrieval-Augmented Generation (RAG)** to allow users to ask natural language questions about their PDF documents and receive accurate, citation-backed answers.

### Key Capabilities
- **Automated Analysis**: Replaces manual document review with AI-powered querying.
- **Enterprise Grade**: Includes audit logging, user identification, and robust error handling.
- **Advanced Extraction**: specialized `table_extractor` handles both text-based and scanned (OCR) PDFs, preserving complex table structures as Markdown.
- **Local Privacy**: Runs entirely locally using **Ollama** and **ChromaDB**, ensuring no data leaves your infrastructure.

---

## 2. System Architecture

The system is built on a modular architecture:

1.  **Frontend / API Layer** (`app.py`): A Flask web application providing a UI and REST API.
2.  **Query Engine** (`enterprise_query_handler.py`): Manages the RAG flow—retrieving relevant context from ChromaDB and generating answers via Ollama (Mistral).
3.  **Ingestion Engine** (`enterprise_populate_database.py`): Handles document loading, text splitting, and vector embedding.
4.  **Data Extraction** (`table_extractor.py`): A hybrid extractor that uses `pdfplumber` for text PDFs and `Tesseract OCR` + `PyMuPDF` for scanned documents.
5.  **Vector Database**: **ChromaDB** stores document embeddings for fast semantic search.
6.  **LLM Server**: **Ollama** hosts the local LLM (Mistral) and embedding model (nomic-embed-text).

---

## 3. Installation & Setup

### Prerequisites
- **OS**: Windows, macOS, or Linux
- **Python**: 3.10+
- **Ollama**: Installed and running ([ollama.com](https://ollama.com))
- **Tesseract OCR** (Optional, for scanned PDFs): Installed and added to system PATH.

### Installation Steps

1.  **Clone the Repository**
    ```bash
    git clone <repository-url>
    cd rag-tutorial-v2-main
    ```

2.  **Set up Python Environment**
    ```bash
    python -m venv venv
    # Windows
    .\venv\Scripts\activate
    # Mac/Linux
    source venv/bin/activate
    ```

3.  **Install Dependencies**
    ```bash
    pip install -r requirements.txt
    ```

4.  **Download AI Models**
    Ensure Ollama is running, then pull the required models:
    ```bash
    ollama pull mistral
    ollama pull nomic-embed-text
    ```

---

## 4. Configuration

Configuration is managed via `config.py` and can be overridden using environment variables.

| Variable | Default | Description |
| :--- | :--- | :--- |
| `CHROMA_PATH` | `chroma` | Path to vector database storage |
| `DATA_PATH` | `data` | Path to source PDF documents |
| `OLLAMA_HOST` | `http://localhost:11434` | URL of Ollama server |
| `LLM_MODEL` | `mistral` | LLM model name |
| `EMBEDDING_MODEL` | `nomic-embed-text` | Embedding model name |
| `AUDIT_LOG_PATH` | `audit_logs` | Path to store audit logs |
| `ENABLE_AUDIT_TRAIL`| `true` | Enable/Disable request logging |

---

## 5. Usage Guide

### A. Web Interface (Recommended)

1.  **Start the Server**
    ```bash
    python app.py
    ```
    The server will start at `http://localhost:5000`.

2.  **Using the UI**
    -   **Upload**: Go to the "Data Management" section to upload PDF files.
    -   **Process**: Click "Update Database" to ingest the uploaded files.
    -   **Query**: Use the main search bar to ask questions.
    -   **Audit**: View query history and logs in the "Audit Log" section.

### B. Command Line Interface (CLI)

#### 1. Ingest Documents
Populate the database with PDFs from the `data/` directory.

```bash
# Standard population
python enterprise_populate_database.py

# Force reset and repopulate
python enterprise_populate_database.py --reset

# Validate files without processing
python enterprise_populate_database.py --validate
```

#### 2. Query Documents
Ask a question via the CLI.

```bash
python enterprise_query_handler.py "What are the audit findings?" \
  --user-id "john_doe" \
  --department "Finance"
```

---

## 6. Key Features in Detail

### Advanced Table Extraction (`table_extractor.py`)
This is a standout feature of the system.
-   **Hybrid Approach**: Automatically detects if a PDF is text-based or scanned.
-   **Text PDFs**: Uses `pdfplumber` to extract tables accurately.
-   **Scanned PDFs**: Uses Tesseract OCR and spatial clustering to reconstruct tables from image coordinates.
-   **Output**: Converts all tables into standard Markdown format (e.g., `| Col1 | Col2 |`) so the LLM can understand the structure.

### Audit Logging
For enterprise compliance, every query is logged to `audit_logs/`.
-   **Format**: JSON Lines (`.jsonl`)
-   **Captured Data**: Timestamp, User ID, Department, Query Text, Response Status, Confidence Score, specific Source Documents used.

### Error Handling
The system includes robust error handling for:
-   Database locks/access issues.
-   Corrupt PDF files.
-   Ollama connection failures.
-   Malformed queries.

---

## 7. API Reference

The Flask application (`app.py`) exposes the following REST endpoints:

-   `POST /api/query`: Execute a RAG query.
    -   Body: `{ "question": "...", "user_id": "...", "department": "..." }`
-   `POST /api/populate`: Trigger database population.
    -   Body: `{ "reset": boolean }`
-   `POST /api/upload-files`: Upload PDF files (multipart/form-data).
-   `GET /api/documents`: List available documents.
-   `GET /api/audit-logs`: Retrieve recent audit log entries.
-   `GET /api/system-status`: Check DB and file system status.
-   `POST /api/reset-all`: **Danger** - Wipes database and data folder.

---

## 8. Directory Structure

```
rag-tutorial-v2-main/
├── app.py                      # Main Web Application
├── config.py                   # Configuration settings
├── enterprise_query_handler.py # Query logic & Audit logging
├── enterprise_populate_database.py # Data ingestion logic
├── table_extractor.py          # PDF & Table extraction engine
├── get_embedding_function.py   # Embedding model wrapper
├── requirements.txt            # Python dependencies
├── data/                       # Storage for PDF input files
├── chroma/                     # Storage for Vector Database
├── audit_logs/                 # Storage for usage logs
└── templates/                  # HTML templates for Web UI
```
