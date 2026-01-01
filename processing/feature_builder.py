"""
Feature Builder for Traffic Prediction
Computes engineered features from raw traffic data for ML models
"""
import pandas as pd
import numpy as np
from datetime import datetime, timedelta, timezone
import psycopg2
from pathlib import Path
import os
import sys

# Add parent directory to path
sys.path.append(str(Path(__file__).parent.parent))

# Database configuration
DB_CONFIG = {
    "host": os.getenv("DB_HOST", "localhost"),
    "port": int(os.getenv("DB_PORT", 5432)),
    "database": os.getenv("DB_NAME", "itms_db"),
    "user": os.getenv("DB_USER", "postgres"),
    "password": os.getenv("DB_PASSWORD", "postgres")
}

def connect_db():
    """Create database connection"""
    return psycopg2.connect(**DB_CONFIG)

def load_raw_data(conn, lookback_hours=24):
    """Load raw traffic data from database"""
    end_time = datetime.now(timezone.utc)
    start_time = end_time - timedelta(hours=lookback_hours)
    
    query = """
        SELECT 
            id,
            timestamp_utc,
            segment_id,
            segment_name,
            speed_kmph,
            congestion_score,
            free_flow_kmph,
            lat,
            lon
        FROM processed_traffic_samples
        WHERE timestamp_utc BETWEEN %s AND %s
        ORDER BY segment_id, timestamp_utc
    """
    
    df = pd.read_sql_query(query, conn, params=(start_time, end_time))
    return df

def compute_lag_features(df, segment_id):
    """Compute lag features for a segment"""
    segment_df = df[df['segment_id'] == segment_id].copy()
    segment_df = segment_df.sort_values('timestamp_utc')
    
    # Lag features (1, 5, 10, 15 minutes)
    segment_df['lag_1min_speed'] = segment_df['speed_kmph'].shift(1)
    segment_df['lag_5min_speed'] = segment_df['speed_kmph'].shift(5)
    segment_df['lag_10min_speed'] = segment_df['speed_kmph'].shift(10)
    segment_df['lag_15min_speed'] = segment_df['speed_kmph'].shift(15)
    
    segment_df['lag_1min_congestion'] = segment_df['congestion_score'].shift(1)
    segment_df['lag_5min_congestion'] = segment_df['congestion_score'].shift(5)
    
    return segment_df

def compute_rolling_features(df):
    """Compute rolling window features"""
    # Rolling means
    df['rolling_mean_5min_speed'] = df['speed_kmph'].rolling(window=5, min_periods=1).mean()
    df['rolling_mean_15min_speed'] = df['speed_kmph'].rolling(window=15, min_periods=1).mean()
    
    # Rolling standard deviations
    df['rolling_std_5min_speed'] = df['speed_kmph'].rolling(window=5, min_periods=2).std()
    df['rolling_std_15min_speed'] = df['speed_kmph'].rolling(window=15, min_periods=2).std()
    
    # Speed change rate
    df['speed_change_rate'] = df['speed_kmph'].diff() / df['speed_kmph'].shift(1)
    
    return df

def compute_temporal_features(df):
    """Compute time-based features"""
    df['hour_of_day'] = df['timestamp_utc'].dt.hour
    df['day_of_week'] = df['timestamp_utc'].dt.dayofweek
    df['is_weekend'] = df['day_of_week'].isin([5, 6])
    df['minute_of_hour'] = df['timestamp_utc'].dt.minute
    
    # Rush hour detection (7-10 AM, 5-8 PM)
    df['is_rush_hour'] = df['hour_of_day'].isin([7, 8, 9, 17, 18, 19])
    
    return df

def compute_neighbor_features(df):
    """Compute features from neighboring segments"""
    # Group by timestamp to get neighbor stats
    neighbor_stats = df.groupby('timestamp_utc').agg({
        'speed_kmph': 'mean',
        'congestion_score': 'mean'
    }).reset_index()
    
    neighbor_stats.columns = ['timestamp_utc', 'neighbor_mean_speed', 'neighbor_mean_congestion']
    
    # Merge back
    df = df.merge(neighbor_stats, on='timestamp_utc', how='left')
    
    return df

def compute_targets(df, segment_id, target_minutes=30):
    """Compute target variables (future values)"""
    segment_df = df[df['segment_id'] == segment_id].copy()
    segment_df = segment_df.sort_values('timestamp_utc')
    
    # Target: speed and congestion 30 minutes ahead
    segment_df['target_speed_30min'] = segment_df['speed_kmph'].shift(-target_minutes)
    segment_df['target_congestion_30min'] = segment_df['congestion_score'].shift(-target_minutes)
    
    return segment_df

def build_features(conn):
    """Main feature building pipeline"""
    print("\n" + "="*60)
    print("Traffic Feature Builder")
    print("="*60)
    
    # Load raw data
    print("\nFetching raw traffic data...")
    raw_data = load_raw_data(conn, lookback_hours=24)
    
    if len(raw_data) == 0:
        print("No raw data found!")
        return pd.DataFrame()
    
    print(f"[OK] Loaded {len(raw_data)} raw samples")
    print(f"  Time range: {raw_data['timestamp_utc'].min()} to {raw_data['timestamp_utc'].max()}")
    print(f"  Segments: {raw_data['segment_id'].nunique()}")
    
    # Process each segment
    print("\nComputing features...")
    all_features = []
    
    for segment_id in raw_data['segment_id'].unique():
        # Get segment data
        segment_df = compute_lag_features(raw_data, segment_id)
        segment_df = compute_rolling_features(segment_df)
        segment_df = compute_temporal_features(segment_df)
        
        # Compute targets
        segment_df = compute_targets(segment_df, segment_id)
        
        all_features.append(segment_df)
        print(f"  [OK] {segment_id}: {len(segment_df)} feature rows")
    
    # Combine all segments
    features_df = pd.concat(all_features, ignore_index=True)
    
    # Add neighbor features (cross-segment)
    features_df = compute_neighbor_features(features_df)
    
    return features_df

def save_features(conn, features_df):
    """Save features to database"""
    if len(features_df) == 0:
        print("No features to save!")
        return
    
    print("\nSaving features to database...")
    
    # Select columns matching database schema
    columns = [
        'timestamp_utc', 'segment_id', 'segment_name',
        'speed_kmph', 'congestion_score', 'free_flow_kmph',
        'lag_1min_speed', 'lag_5min_speed', 'lag_10min_speed', 'lag_15min_speed',
        'lag_1min_congestion', 'lag_5min_congestion',
        'rolling_mean_5min_speed', 'rolling_mean_15min_speed',
        'rolling_std_5min_speed', 'rolling_std_15min_speed',
        'speed_change_rate',
        'hour_of_day', 'day_of_week', 'is_weekend', 'is_rush_hour', 'minute_of_hour',
        'neighbor_mean_speed', 'neighbor_mean_congestion',
        'target_speed_30min', 'target_congestion_30min'
    ]
    
    # Rename columns to match database
    rename_map = {
        'speed_kmph': 'current_speed',
        'congestion_score': 'current_congestion',
        'free_flow_kmph': 'free_flow_speed'
    }
    
    save_df = features_df[columns].rename(columns=rename_map).copy()
    
    # Insert with upsert (update on conflict)
    cursor = conn.cursor()
    
    insert_query = """
        INSERT INTO training_features (
            timestamp_utc, segment_id, segment_name,
            current_speed, current_congestion, free_flow_speed,
            lag_1min_speed, lag_5min_speed, lag_10min_speed, lag_15min_speed,
            lag_1min_congestion, lag_5min_congestion,
            rolling_mean_5min_speed, rolling_mean_15min_speed,
            rolling_std_5min_speed, rolling_std_15min_speed,
            speed_change_rate,
            hour_of_day, day_of_week, is_weekend, is_rush_hour, minute_of_hour,
            neighbor_mean_speed, neighbor_mean_congestion,
            target_speed_30min, target_congestion_30min
        ) VALUES (
            %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s,
            %s, %s, %s, %s, %s, %s, %s, %s, %s
        )
        ON CONFLICT (timestamp_utc, segment_id) 
        DO UPDATE SET
            current_speed = EXCLUDED.current_speed,
            current_congestion = EXCLUDED.current_congestion,
            target_speed_30min = EXCLUDED.target_speed_30min,
            target_congestion_30min = EXCLUDED.target_congestion_30min
    """
    
    # Insert in batches
    rows_inserted = 0
    for _, row in save_df.iterrows():
        try:
            cursor.execute(insert_query, tuple(row))
            rows_inserted += 1
        except Exception as e:
            continue
    
    conn.commit()
    cursor.close()
    
    # Count rows with targets
    rows_with_targets = save_df['target_speed_30min'].notna().sum()
    
    print("\n" + "="*60)
    print("Feature Building Complete")
    print("="*60)
    print(f"Total feature rows: {len(save_df)}")
    print(f"Rows with targets: {rows_with_targets} (ready for ML)")
    print(f"Saved to database: {rows_inserted} rows")

def main():
    """Main entry point"""
    import argparse
    
    parser = argparse.ArgumentParser(description="Build traffic prediction features")
    parser.add_argument("--once", action="store_true", help="Run once and exit")
    parser.add_argument("--continuous", action="store_true", help="Run continuously")
    parser.add_argument("--interval", type=int, default=300, help="Interval in seconds for continuous mode")
    args = parser.parse_args()
    
    try:
        if args.continuous:
            import time
            print("Running in continuous mode...")
            while True:
                conn = connect_db()
                features_df = build_features(conn)
                save_features(conn, features_df)
                conn.close()
                print(f"\nWaiting {args.interval} seconds...")
                time.sleep(args.interval)
        else:
            # Single run
            conn = connect_db()
            features_df = build_features(conn)
            save_features(conn, features_df)
            conn.close()
            
    except KeyboardInterrupt:
        print("\n\nStopped by user")
    except Exception as e:
        print(f"\nError: {e}")
        import traceback
        traceback.print_exc()
        sys.exit(1)

if __name__ == "__main__":
    main()
