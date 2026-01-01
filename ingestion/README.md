# Data Ingestion

Loads raw JSON traffic data from `data/raw/` into PostgreSQL database.

## Prerequisites

1. **PostgreSQL with PostGIS installed**
2. **Database initialized**: Run `python infra/init_db.py`
3. **Dependencies installed**: See installation below

## Installation

```powershell
# Install required packages
pip install psycopg2-binary python-dotenv
```

Or install all project dependencies:
```powershell
pip install -r requirements.txt
```

## Configuration

Update `.env.example` with your PostgreSQL credentials:
```
DB_HOST=localhost
DB_PORT=5432
DB_NAME=itms_db
DB_USER=postgres
DB_PASSWORD=your_password
```

## Usage

### One-time ingestion
Load all JSON files from `data/raw/` and move them to `data/processed/`:
```powershell
python ingestion/load_raw_to_db.py
```

### Keep files in place (don't move)
```powershell
python ingestion/load_raw_to_db.py --no-move
```

### Continuous ingestion (recommended for production)
Automatically ingest new files every 60 seconds:
```powershell
python ingestion/load_raw_to_db.py --continuous
```

Custom interval (e.g., every 5 minutes):
```powershell
python ingestion/load_raw_to_db.py --continuous --interval 300
```

## How it works

1. **Scans** `data/raw/` for JSON files
2. **Parses** each file and extracts traffic data
3. **Inserts** into `processed_traffic_samples` table
4. **Deduplicates** by ID (skips records that already exist)
5. **Creates** PostGIS geography point from lat/lon
6. **Moves** processed files to `data/processed/` (optional)

## Database Schema

The script inserts into:
```sql
processed_traffic_samples (
  id, timestamp_utc, segment_id, segment_name,
  lat, lon, speed_kmph, free_flow_kmph, congestion_score,
  geom, created_at, ...
)
```

## Workflow

```
producer/tomtom_producer.py  →  data/raw/*.json  →  ingestion/load_raw_to_db.py  →  PostgreSQL
```

## Troubleshooting

**Connection error**: Make sure PostgreSQL is running and credentials are correct

**Schema error**: Run `python infra/init_db.py` first

**Duplicate key errors**: This is normal - the script skips duplicates automatically
