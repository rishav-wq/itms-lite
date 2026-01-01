#!/bin/bash
# Train or retrain ML model
# Run every 30 minutes with cron

set -e  # Exit on error

# Change to project directory
cd "$(dirname "$0")/.."

# Activate virtual environment
source .venv/bin/activate

# Log timestamp
echo "$(date '+%Y-%m-%d %H:%M:%S') - Starting model training check"

# Run continuous training (will check if retraining needed)
echo "  Checking if model retraining needed..."
python ml/continuous_training.py --once

echo "  ✓ Model training check complete"

# Deactivate virtual environment
deactivate
