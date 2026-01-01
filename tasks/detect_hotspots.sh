#!/bin/bash
# Detect traffic hotspots and anomalies
# Run every 5 minutes with cron

set -e  # Exit on error

# Change to project directory
cd "$(dirname "$0")/.."

# Activate virtual environment
source .venv/bin/activate

# Log timestamp
echo "$(date '+%Y-%m-%d %H:%M:%S') - Starting hotspot detection"

# Run anomaly detection
echo "  Detecting anomalies and hotspots..."
python processing/anomaly_detector.py

echo "  ✓ Hotspot detection complete"

# Deactivate virtual environment
deactivate
