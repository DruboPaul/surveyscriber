#!/bin/bash

# Get the absolute path of the current directory
PROJECT_DIR="$(pwd)"

echo "Starting SurveyScriber Local Environment..."
echo "Project Directory: $PROJECT_DIR"
echo "Opening Backend Terminal..."

# Open Backend Terminal
osascript <<EOF
tell application "Terminal"
    activate
    do script "cd \"$PROJECT_DIR\" && echo 'Starting Backend...' && python -m uvicorn backend.main:app --reload --port 8000"
end tell
EOF

echo "Opening Frontend Terminal..."

# Open Frontend Terminal
osascript <<EOF
tell application "Terminal"
    do script "cd \"$PROJECT_DIR/frontend/web\" && echo 'Starting Frontend...' && npm run dev"
end tell
EOF

echo "Done! Check the new terminal windows for logs."
