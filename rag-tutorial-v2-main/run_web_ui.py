#!/usr/bin/env python
"""
RAG Enterprise System - Web UI Startup
"""
import sys
import os
from pathlib import Path

# Add project to path
project_path = Path(__file__).parent
sys.path.insert(0, str(project_path))

if __name__ == '__main__':
    print("\n" + "="*60)
    print("🚀 RAG ENTERPRISE SYSTEM - WEB INTERFACE")
    print("="*60)
    print("\n📊 Starting web server...")
    print("\n✅ Open your browser and go to: http://localhost:5000")
    print("\n📝 Features:")
    print("   • Ask questions about your documents")
    print("   • View document statistics")
    print("   • Manage database")
    print("   • Track audit logs")
    print("   • Control system operations")
    print("\n" + "="*60 + "\n")
    
    from app import app
    app.run(debug=False, host='0.0.0.0', port=5000, use_reloader=False)
