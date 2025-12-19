#!/usr/bin/env python3
"""
SurveyScriber Backend Launcher
Standalone entry point for PyInstaller bundling
"""

import sys
import os

# Add the project root to path for imports
if getattr(sys, 'frozen', False):
    # Running as compiled
    bundle_dir = sys._MEIPASS
    app_dir = os.path.dirname(sys.executable)
else:
    # Running as script
    bundle_dir = os.path.dirname(os.path.abspath(__file__))
    app_dir = bundle_dir

# Change to app directory for data files
os.chdir(app_dir)

# Ensure data directories exist
os.makedirs("data/uploads", exist_ok=True)
os.makedirs("data/output", exist_ok=True)

# Import and run the app
import uvicorn

if __name__ == "__main__":
    print("🚀 Starting SurveyScriber Backend...")
    print(f"📁 Working directory: {os.getcwd()}")
    print("🌐 API running at http://localhost:8000")
    print("📖 API docs at http://localhost:8000/docs")
    print("-" * 50)
    
    uvicorn.run(
        "backend.main:app",
        host="127.0.0.1",
        port=8000,
        log_level="info"
    )
