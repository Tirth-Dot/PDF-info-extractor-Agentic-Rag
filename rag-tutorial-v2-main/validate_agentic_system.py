"""
System validator and initialization script for Agentic RAG
Checks environment, dependencies, and prepares the system
"""

import sys
import logging
from pathlib import Path
import json

# Configure logging
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(levelname)s - %(message)s'
)
logger = logging.getLogger(__name__)

def check_python_version():
    """Check Python version compatibility"""
    version = sys.version_info
    if version.major < 3 or (version.major == 3 and version.minor < 8):
        logger.error(f"Python 3.8+ required. Current: {version.major}.{version.minor}")
        return False
    logger.info(f"OK Python {version.major}.{version.minor} detected")
    return True

def check_required_directories():
    """Create required directories"""
    directories = [
        "data",
        "chroma",
        "logs",
        "audit_logs",
        "memory",
        "templates"
    ]
    
    for dir_path in directories:
        Path(dir_path).mkdir(exist_ok=True, parents=True)
        logger.info(f"OK Directory ensured: {dir_path}/")
    
    return True

def check_required_packages():
    """Check if required packages are installed"""
    # Map package names to import names (handle hyphen to underscore conversion)
    packages_to_check = {
        'flask': 'flask',
        'langchain': 'langchain',
        'langchain-chroma': 'langchain_chroma',
        # 'langchain-ollama': 'langchain_ollama',  # Skipped as we fallback to community
        'chromadb': 'chromadb',
        'pypdf': 'pypdf',
        'pytest': 'pytest',
        'python-dotenv': 'dotenv',
        'pandas': 'pandas',
        'openpyxl': 'openpyxl'
    }
    
    missing = []
    for package_name, import_name in packages_to_check.items():
        try:
            __import__(import_name)
            logger.info(f"OK {package_name} installed")
        except ImportError:
            missing.append(package_name)
            logger.warning(f"NOT {package_name} NOT installed")
    
    if missing:
        logger.error(f"\nMissing packages: {', '.join(missing)}")
        logger.info(f"Install with: pip install {' '.join(missing)}")
        return False
    
    return True

def check_ollama_connection():
    """Check if Ollama is running"""
    try:
        import requests
        response = requests.get("http://localhost:11434/api/tags", timeout=5)
        if response.status_code == 200:
            logger.info("OK Ollama service running")
            return True
    except:
        pass
    
    logger.warning("NOT Ollama not detected at http://localhost:11434")
    logger.info("  Start Ollama with: ollama serve")
    logger.info("  Then pull models: ollama pull mistral && ollama pull nomic-embed-text")
    return False

def check_documents():
    """Check for documents in data folder"""
    data_dir = Path("data")
    if not data_dir.exists():
        logger.warning("NOT No data/ directory found")
        logger.info("  Place PDF files in data/ folder before populating database")
        return False
    
    pdf_files = list(data_dir.glob("*.pdf"))
    if not pdf_files:
        logger.warning(f"NOT No PDF files in data/")
        logger.info("  Add PDF documents to data/ folder before populating")
    else:
        logger.info(f"OK Found {len(pdf_files)} PDF file(s) in data/")
    
    return True

def check_vector_database():
    """Check vector database status"""
    chroma_dir = Path("chroma")
    if not chroma_dir.exists():
        logger.info("NOT Vector database not initialized")
        logger.info("  Run 'python populate_database.py' or use web UI to populate")
        return False
    
    sqlite_file = chroma_dir / "chroma.sqlite3"
    if sqlite_file.exists():
        size_mb = sqlite_file.stat().st_size / (1024 * 1024)
        logger.info(f"OK Vector database found ({size_mb:.2f} MB)")
        return True
    
    logger.warning("NOT Vector database appears empty")
    return False

def initialize_agentic_system():
    """Initialize agentic RAG specific components"""
    try:
        # Create memory files structure
        memory_dir = Path("memory")
        memory_dir.mkdir(exist_ok=True, parents=True)
        
        # Create initialization marker
        init_file = memory_dir / ".initialized"
        init_file.write_text(json.dumps({
            "initialized_at": __import__('datetime').datetime.now().isoformat(),
            "components": [
                "memory_manager",
                "agentic_query_handler",
                "tool_agent"
            ]
        }))
        
        logger.info("OK Agentic RAG system initialized")
        return True
    except Exception as e:
        logger.error(f"NOT Failed to initialize agentic system: {e}")
        return False

def main():
    """Run full system validation"""
    print("\n" + "="*60)
    print("Agentic RAG System Validator")
    print("="*60 + "\n")
    
    checks = [
        ("Python Version", check_python_version),
        ("Required Directories", check_required_directories),
        ("Required Packages", check_required_packages),
        ("Ollama Service", check_ollama_connection),
        ("Documents", check_documents),
        ("Vector Database", check_vector_database),
        ("Agentic System", initialize_agentic_system),
    ]
    
    results = []
    for check_name, check_func in checks:
        print(f"\nChecking {check_name}...")
        try:
            result = check_func()
            results.append((check_name, result))
        except Exception as e:
            logger.error(f"Error during {check_name}: {e}")
            results.append((check_name, False))
    
    # Summary
    print("\n" + "="*60)
    print("Validation Summary")
    print("="*60)
    
    for check_name, result in results:
        status = "OK" if result else "NOT"
        print(f"{status} {check_name}")
    
    all_passed = all(result for _, result in results)
    
    if all_passed:
        print("\nOK All checks passed! You're ready to use Agentic RAG.")
        print("\nNext steps:")
        print("1. Start CLI: python agentic_rag_cli.py --mode interactive")
        print("2. Or start web UI: python app_agentic.py")
    else:
        print("\nNOT Some checks failed. Please address the warnings above.")
    
    print("="*60 + "\n")

if __name__ == "__main__":
    main()
