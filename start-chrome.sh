#!/bin/bash

# Helper script to start Chrome with remote debugging enabled

echo "Starting Chrome with remote debugging on port 9222..."
echo ""
echo "⚠️  Note: This will open a new Chrome instance."
echo "    You may need to log in to your accounts again."
echo ""

# Check if Chrome is installed
if [ ! -d "/Applications/Google Chrome.app" ]; then
    echo "❌ Error: Chrome not found at /Applications/Google Chrome.app"
    echo ""
    echo "If you're using Edge, run this instead:"
    echo "/Applications/Microsoft\\ Edge.app/Contents/MacOS/Microsoft\\ Edge --remote-debugging-port=9222"
    exit 1
fi

# Start Chrome with remote debugging
/Applications/Google\ Chrome.app/Contents/MacOS/Google\ Chrome --remote-debugging-port=9222
