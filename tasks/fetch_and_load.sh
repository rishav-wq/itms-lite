#!/bin/bash
# Fetch traffic data and load into database
# Run every 5 minutes with cron

set -e  # Exit on error

# Change to project directory
cd "$(dirname "$0")/.."

# Activate virtual environment
source .venv/bin/activate

# Log timestamp
echo "$(date '+%Y-%m-%d %H:%M:%S') - Starting data fetch and load"

# Fetch fresh data from TomTom
echo "  Fetching traffic data from TomTom API..."
python producer/tomtom_producer.py --once

# Load raw JSON to database
echo "  Loading data into PostgreSQL..."
python ingestion/load_raw_to_db.py --once

echo "  ✓ Data fetch and load complete"

# Deactivate virtual environment
deactivate
