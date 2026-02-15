# RAG Enterprise System

A comprehensive Retrieval-Augmented Generation (RAG) system featuring both a modern Web UI and command-line tools. This project allows you to build a local knowledge base from PDF documents and query it using local LLMs via Ollama.

## 📚 Resources & Tech Stack

This project is built using the following core technologies and libraries:

*   **Core Logic**: [Python 3.10+](https://www.python.org/)
*   **Web Framework**: [Flask](https://flask.palletsprojects.com/) (Web UI)
*   **LLM & Embeddings**: [Ollama](https://ollama.com/) (Local Large Language Models)
*   **Vector Database**: [ChromaDB](https://www.trychroma.com/) (Document storage & retrieval)
*   **RAG Framework**: [LangChain](https://www.langchain.com/)
    *   `langchain-community`: Community integrations
    *   `langchain-ollama`: Ollama integration
    *   `langchain-chroma`: ChromaDB integration
*   **Document Processing**: `pypdf` (PDF parsing)
*   **Data Analysis**: `pandas`, `openpyxl` (Log export & analysis)
*   **Testing**: `pytest`

## 📂 Project Structure

```text
rag-tutorial-v2-main/
├── app.py                          # Main Flask application (Web UI backend)
├── run_web_ui.py                   # Startup script for the Web UI
├── config.py                       # Configuration settings
├── enterprise_populate_database.py # Robust script for ingesting PDFs into the DB
├── enterprise_query_handler.py     # Logic for handling queries and generating answers
├── populate_database.py            # Simple CLI script for database population
├── query_data.py                   # Simple CLI script for querying
├── requirements.txt                # Python dependencies
├── data/                           # Directory to store source PDF documents
├── chroma/                         # Directory where ChromaDB stores vector data
├── audit_logs/                     # Directory for storing query/usage logs
└── templates/                      # HTML templates for the Web UI
```

## ⚙️ Working Structure

The system operates on a standard RAG pipeline:

1.  **Ingestion & Embedding**:
    *   **Input**: PDF documents are placed in the `data/` folder.
    *   **Processing**: The system (`enterprise_populate_database.py`) loads these PDFs using `PyPDFDirectoryLoader`.
    *   **Splitting**: Documents are split into smaller chunks (800 characters with 80 overlap) using `RecursiveCharacterTextSplitter` to maintain context.
    *   **Embedding**: Each chunk is converted into a vector embedding using the `nomic-embed-text` model via Ollama.
    *   **Storage**: Embeddings are stored locally in the `chroma/` directory using ChromaDB.

2.  **Retrieval & Generation**:
    *   **Query**: A user asks a question via the Web UI or CLI.
    *   **Search**: The system converts the question into an embedding and queries ChromaDB for the most relevant document chunks.
    *   **Context**: The retrieved chunks are combined to form a context.
    *   **Generation**: The original question + the retrieved context are sent to the local LLM (`mistral` by default) via Ollama.
    *   **Response**: The LLM generates an answer based *only* on the provided context.

## 🚀 Setup & Installation

### 1. Prerequisites
*   **Python 3.10+** installed.
*   **Ollama** installed and running. [Download Ollama](https://ollama.com/).

### 2. Install Models
Pull the required models using Ollama:
```bash
ollama pull mistral
ollama pull nomic-embed-text
```

### 3. Setup Project
Clone the repository and install dependencies:
```bash
# Create virtual environment
python -m venv .venv

# Activate environment
# Windows:
.venv\Scripts\activate
# Mac/Linux:
source .venv/bin/activate

# Install dependencies
pip install -r requirements.txt
```

## 🖥️ Usage

### Web Interface (Recommended)
The Web UI provides a complete interface for managing valid documents, querying, and viewing logs.

1.  **Start the Web UI**:
    ```bash
    python run_web_ui.py
    ```
2.  Open your browser and navigate to `http://localhost:5000`.

**Features**:
*   **Chat Interface**: Ask questions and get answers with sources.
*   **Database Management**: formatting and re-populating the database from the UI.
*   **Analytics**: View usage statistics and audit logs.

### Command Line Interface (CLI)

**1. Populate Database**:
Process PDFs in the `data/` folder:
```bash
python enterprise_populate_database.py
# Or for a full reset:
python enterprise_populate_database.py --reset
```

**2. Query**:
Ask a quick question from the terminal:
```bash
python query_data.py "What is the core value proposition?"
```

## 🧪 Testing

Run the automated test suite to verify system integrity:
```bash
pytest
```
