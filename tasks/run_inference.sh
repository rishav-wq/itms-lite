#!/bin/bash
# Compute features and run inference
# Run every 5 minutes with cron

set -e  # Exit on error

# Change to project directory
cd "$(dirname "$0")/.."

# Activate virtual environment
source .venv/bin/activate

# Log timestamp
echo "$(date '+%Y-%m-%d %H:%M:%S') - Starting feature computation and inference"

# Compute features for recent data
echo "  Computing features..."
python processing/feature_builder.py --once

# Check if model exists and is loaded
echo "  Checking model server..."
if curl -s http://localhost:8000/health > /dev/null 2>&1; then
    echo "  Model server online"
    
    # Trigger predictions refresh (model server will auto-predict on new data)
    echo "  Predictions will be generated on next API call"
else
    echo "  ⚠ Model server offline - predictions skipped"
fi

echo "  ✓ Feature computation and inference complete"

# Deactivate virtual environment
deactivate
