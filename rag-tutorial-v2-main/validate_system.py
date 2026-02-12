#!/usr/bin/env python3
"""
RAG System Validation & Test Runner
Validates environment and runs available tests
"""

import subprocess
import sys
import os
from pathlib import Path

def check_environment():
    """Check if environment is properly configured"""
    print("="*60)
    print("RAG ENTERPRISE SYSTEM - ENVIRONMENT VALIDATION")
    print("="*60)
    
    checks = {
        "Python": check_python(),
        "Required Files": check_files(),
        "Directory Structure": check_directories(),
        "Dependencies": check_dependencies(),
    }
    
    print("\nValidation Results:")
    print("-"*60)
    for check_name, status in checks.items():
        status_icon = "✅" if status else "❌"
        print(f"{status_icon} {check_name}")
    
    return all(checks.values())

def check_python():
    """Check Python version"""
    version = sys.version_info
    is_valid = version.major >= 3 and version.minor >= 10
    print(f"\nPython Version: {version.major}.{version.minor}.{version.micro}")
    return is_valid

def check_files():
    """Check required files exist"""
    required_files = [
        "enterprise_query_handler.py",
        "enterprise_populate_database.py",
        "get_embedding_function.py",
        "config.py",
        "test_enterprise.py",
        "requirements.txt",
    ]
    
    missing = []
    for file in required_files:
        if not Path(file).exists():
            missing.append(file)
    
    if missing:
        print(f"\nMissing Files: {', '.join(missing)}")
        return False
    
    print(f"\n✓ All {len(required_files)} required files found")
    return True

def check_directories():
    """Check required directories exist"""
    dirs = ["chroma", "audit_logs", "data"]
    for dir_name in dirs:
        Path(dir_name).mkdir(exist_ok=True)
    
    print(f"\n✓ Directory structure ready")
    return True

def check_dependencies():
    """Check if required Python packages are installed"""
    try:
        import langchain
        import chromadb
        import pytest
        print(f"\n✓ Core dependencies installed")
        return True
    except ImportError as e:
        print(f"\n❌ Missing dependency: {e}")
        print("   Run: pip install -r requirements.txt")
        return False

def run_tests():
    """Run pytest tests"""
    print("\n" + "="*60)
    print("RUNNING TESTS")
    print("="*60)
    
    try:
        # Run unit tests only (not integration tests)
        result = subprocess.run(
            [sys.executable, "-m", "pytest", "test_enterprise.py", 
             "-v", "-m", "not integration", "--tb=short"],
            capture_output=False
        )
        return result.returncode == 0
    except Exception as e:
        print(f"Error running tests: {e}")
        return False

def print_next_steps():
    """Print next steps for user"""
    print("\n" + "="*60)
    print("NEXT STEPS")
    print("="*60)
    print("""
1. PREPARE DATA:
   - Create PDF files in data/ folder
   - Example: data/sample_document.pdf

2. POPULATE DATABASE:
   - Run: python enterprise_populate_database.py

3. TEST SYSTEM (requires Ollama running):
   - Terminal 1: ollama serve
   - Terminal 2: python enterprise_query_handler.py "Test question"

4. PRODUCTION DEPLOYMENT:
   - See ENTERPRISE_DEPLOYMENT.md for detailed instructions
   - Configure environment variables in .env file

5. INTEGRATION:
   - Use enterprise_query_handler.EnterpriseRAGQueryHandler in your code
   - See README_ENTERPRISE.md for API examples
    """)

def main():
    """Main entry point"""
    # Check environment
    env_ok = check_environment()
    
    if not env_ok:
        print("\n⚠️  Environment check failed. Please fix issues above.")
        print("   Run: pip install -r requirements.txt")
        sys.exit(1)
    
    # Run tests
    print("\n")
    tests_ok = run_tests()
    
    # Print summary
    print("\n" + "="*60)
    if env_ok and tests_ok:
        print("✅ SYSTEM READY FOR USE")
        print("="*60)
    else:
        print("⚠️  SOME CHECKS FAILED - See details above")
        print("="*60)
    
    print_next_steps()
    
    sys.exit(0 if env_ok else 1)

if __name__ == "__main__":
    main()
