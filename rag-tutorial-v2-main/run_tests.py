#!/usr/bin/env python
"""Test runner script for the RAG application"""

import subprocess
import sys

# Try to run pytest
try:
    result = subprocess.run([sys.executable, "-m", "pytest", "test_rag.py", "-v"], 
                          capture_output=False)
    sys.exit(result.returncode)
except Exception as e:
    print(f"Error running tests: {e}")
    sys.exit(1)
