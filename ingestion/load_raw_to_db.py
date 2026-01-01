"""
Load raw JSON traffic data into PostgreSQL database
Reads JSON files from data/raw/ and inserts into processed_traffic_samples table
"""
import json
import os
import uuid
from pathlib import Path
from datetime import datetime
import psycopg2
from psycopg2.extras import execute_values
from dotenv import load_dotenv

# Load environment variables
load_dotenv(Path(__file__).parent.parent / ".env.example")

# Configuration
DB_CONFIG = {
    "host": os.getenv("DB_HOST", "localhost"),
    "port": int(os.getenv("DB_PORT", 5432)),
    "database": os.getenv("DB_NAME", "itms_db"),
    "user": os.getenv("DB_USER", "postgres"),
    "password": os.getenv("DB_PASSWORD", "postgres")
}

RAW_DATA_DIR = Path(__file__).parent.parent / "data" / "raw"
PROCESSED_DIR = Path(__file__).parent.parent / "data" / "processed"
PROCESSED_DIR.mkdir(parents=True, exist_ok=True)

def connect_db():
    """Create database connection"""
    try:
        conn = psycopg2.connect(**DB_CONFIG)
        return conn
    except Exception as e:
        print(f"❌ Database connection failed: {e}")
        print("\n⚠️  Make sure to:")
        print("   1. PostgreSQL is running")
        print("   2. Run: python infra/init_db.py")
        print("   3. Update .env.example with correct credentials")
        return None

def parse_json_file(filepath):
    """Parse a single JSON file and extract traffic data"""
    try:
        with open(filepath, 'r') as f:
            data = json.load(f)
        
        # Handle both TomTom format and synthetic format
        if 'segment_name' in data:
            # TomTom format
            # Generate proper UUID from the id (which might be a string like "Airport_Road_1763919246")
            record_id = data.get('id', str(uuid.uuid4()))
            # If id is not a valid UUID, generate one using uuid5 based on the id string
            try:
                uuid.UUID(record_id)  # Test if valid UUID
            except ValueError:
                # Create deterministic UUID from the string id
                record_id = str(uuid.uuid5(uuid.NAMESPACE_DNS, record_id))
            
            record = {
                'id': record_id,
                'timestamp_utc': data['timestamp'],
                'segment_id': data.get('segment_id', data['segment_name']),
                'segment_name': data['segment_name'],
                'lat': data['coordinates']['lat'],
                'lon': data['coordinates']['lon'],
                'speed_kmph': data['current_speed'],
                'free_flow_kmph': data['free_flow_speed'],
                'congestion_score': data['congestion'],
                'current_travel_time': data.get('current_travel_time'),
                'free_flow_travel_time': data.get('free_flow_travel_time'),
                'confidence': data.get('confidence'),
                'road_closure': data.get('road_closure', False)
            }
        else:
            # Synthetic format (fallback)
            record = {
                'id': data.get('id', str(uuid.uuid4())),
                'timestamp_utc': data['timestamp'],
                'segment_id': data.get('segment_id', 'unknown'),
                'segment_name': data.get('segment_id', 'unknown'),
                'lat': data['lat'],
                'lon': data['lon'],
                'speed_kmph': data['speed'],
                'free_flow_kmph': data['free_flow'],
                'congestion_score': data['congestion'],
                'current_travel_time': None,
                'free_flow_travel_time': None,
                'confidence': None,
                'road_closure': False
            }
        
        return record
    except Exception as e:
        print(f"❌ Error parsing {filepath.name}: {e}")
        return None

def insert_records(conn, records):
    """Batch insert records into database with deduplication"""
    if not records:
        return 0
    
    cursor = conn.cursor()
    
    # Prepare data for insertion
    insert_data = []
    for rec in records:
        insert_data.append((
            rec['id'],
            rec['timestamp_utc'],
            rec['segment_id'],
            rec['segment_name'],
            rec['lat'],
            rec['lon'],
            rec['speed_kmph'],
            rec['free_flow_kmph'],
            rec['congestion_score'],
            rec['current_travel_time'],
            rec['free_flow_travel_time'],
            rec['confidence'],
            rec['road_closure']
        ))
    
    # Insert with ON CONFLICT DO NOTHING (dedupe by id)
    insert_query = """
        INSERT INTO processed_traffic_samples 
        (id, timestamp_utc, segment_id, segment_name, lat, lon, 
         speed_kmph, free_flow_kmph, congestion_score,
         current_travel_time, free_flow_travel_time, confidence, road_closure,
         geom)
        VALUES %s
        ON CONFLICT (id) DO NOTHING
    """
    
    # Add geography point calculation
    template = """(
        %s::uuid, %s::timestamptz, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s,
        ST_SetSRID(ST_MakePoint(%s, %s), 4326)::geography
    )"""
    
    # Duplicate lon, lat for geography column
    insert_data_with_geom = [
        row + (row[5], row[4])  # Add lon, lat for ST_MakePoint
        for row in insert_data
    ]
    
    try:
        execute_values(cursor, insert_query, insert_data_with_geom, template=template)
        conn.commit()
        inserted = cursor.rowcount
        cursor.close()
        return inserted
    except Exception as e:
        print(f"❌ Database insert error: {e}")
        conn.rollback()
        cursor.close()
        return 0

def move_to_processed(filepath):
    """Move processed file to processed directory"""
    try:
        dest = PROCESSED_DIR / filepath.name
        filepath.rename(dest)
    except Exception as e:
        print(f"⚠️  Could not move {filepath.name}: {e}")

def load_raw_files(batch_size=100, move_files=True):
    """Load all JSON files from raw directory"""
    
    # Get all JSON files
    json_files = list(RAW_DATA_DIR.glob("*.json"))
    
    if not json_files:
        print("No JSON files found in data/raw/")
        return
    
    print(f"Found {len(json_files)} JSON files to process")
    
    # Connect to database
    conn = connect_db()
    if not conn:
        return
    
    # Process in batches
    total_inserted = 0
    total_skipped = 0
    
    for i in range(0, len(json_files), batch_size):
        batch = json_files[i:i + batch_size]
        records = []
        
        for filepath in batch:
            record = parse_json_file(filepath)
            if record:
                records.append(record)
        
        # Insert batch
        if records:
            inserted = insert_records(conn, records)
            total_inserted += inserted
            total_skipped += len(records) - inserted
            
            print(f"Batch {i//batch_size + 1}: Inserted {inserted}, Skipped {len(records) - inserted} (duplicates)")
            
            # Move processed files
            if move_files:
                for filepath in batch:
                    move_to_processed(filepath)
    
    conn.close()
    
    print("\n" + "=" * 60)
    print("Ingestion Complete")
    print("=" * 60)
    print(f"Total inserted: {total_inserted}")
    print(f"Total skipped: {total_skipped} (duplicates)")
    print(f"Processed files moved to: {PROCESSED_DIR}")

def continuous_ingestion(interval=60):
    """Run ingestion continuously at specified interval (seconds)"""
    import time
    
    print(f"Starting continuous ingestion (every {interval}s)")
    print("Press Ctrl+C to stop\n")
    
    try:
        while True:
            print(f"\n[{datetime.now().strftime('%Y-%m-%d %H:%M:%S')}] Running ingestion...")
            load_raw_files(move_files=True)
            print(f"Waiting {interval}s...")
            time.sleep(interval)
    except KeyboardInterrupt:
        print("\n\nStopped by user")

def main():
    import argparse
    
    parser = argparse.ArgumentParser(description="Load raw traffic data into PostgreSQL")
    parser.add_argument("--continuous", action="store_true", help="Run continuously")
    parser.add_argument("--interval", type=int, default=60, help="Interval in seconds for continuous mode")
    parser.add_argument("--no-move", action="store_true", help="Don't move files after processing")
    
    args = parser.parse_args()
    
    if args.continuous:
        continuous_ingestion(args.interval)
    else:
        load_raw_files(move_files=not args.no_move)

if __name__ == "__main__":
    main()
