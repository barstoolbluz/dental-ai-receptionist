#!/bin/bash
#
# Quick Demo Launcher for Dental AI Receptionist
#

echo ""
echo "🦷 Dental AI Receptionist - MVP Demo Launcher"
echo "============================================="
echo ""
echo "Starting the interactive demo interface..."
echo ""

# Check if in Flox environment
if [ -z "$FLOX_ENV" ]; then
    echo "Activating Flox environment..."
    eval "$(flox activate)"
fi

# Launch demo
echo "Demo server starting on http://localhost:8080"
echo ""
echo "Features you can test:"
echo "  • Live chat simulator with AI responses"
echo "  • Multiple conversation scenarios"
echo "  • Real-time metrics dashboard"
echo "  • Voice call and social media DM handling"
echo "  • Appointment booking flow"
echo "  • Emergency escalation logic"
echo ""
echo "Press Ctrl+C to stop the demo"
echo ""

cd "$(dirname "$0")"
python -m uvicorn src.demo_app:app --host 0.0.0.0 --port 8080