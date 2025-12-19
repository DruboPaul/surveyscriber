"""
Entry point for the bundled backend executable.
This file is used by PyInstaller to create the standalone .exe
"""
import os
import sys

# Add the current directory to path for module resolution
if getattr(sys, 'frozen', False):
    # Running as compiled executable
    application_path = sys._MEIPASS
    os.chdir(os.path.dirname(sys.executable))
else:
    # Running as script
    application_path = os.path.dirname(os.path.abspath(__file__))

sys.path.insert(0, application_path)

# Create data directory if it doesn't exist
os.makedirs('data/uploads', exist_ok=True)
os.makedirs('data/output', exist_ok=True)

# Import and run the FastAPI app
import uvicorn

if __name__ == "__main__":
    print("Starting SurveyScriber Backend Server...")
    print(f"   Working directory: {os.getcwd()}")
    print(f"   Application path: {application_path}")
    
    # Import the app after setting up paths
    from backend.main import app
    
    uvicorn.run(
        app,
        host="127.0.0.1",
        port=8000,
        log_level="info"
    )
