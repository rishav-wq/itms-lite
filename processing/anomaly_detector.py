"""
Traffic Anomaly Detection and Hotspot Identification
Detects unusual traffic patterns, accidents, and incidents
"""
import pandas as pd
import numpy as np
from datetime import datetime, timedelta
from sklearn.ensemble import IsolationForest
from sklearn.cluster import DBSCAN
from sklearn.preprocessing import StandardScaler
import sys
import os
from pathlib import Path

# Add parent directory to path for imports
sys.path.insert(0, str(Path(__file__).parent.parent))

import psycopg2
from dotenv import load_dotenv

# Load environment
load_dotenv(Path(__file__).parent.parent / ".env.example")

def connect_db():
    """Connect to PostgreSQL database"""
    return psycopg2.connect(
        host=os.getenv("DB_HOST", "localhost"),
        port=int(os.getenv("DB_PORT", 5432)),
        database=os.getenv("DB_NAME", "itms_db"),
        user=os.getenv("DB_USER", "postgres"),
        password=os.getenv("DB_PASSWORD", "postgres")
    )

def load_recent_data(hours_back: int = 24):
    """Load recent traffic data for anomaly detection"""
    conn = connect_db()
    
    query = """
        SELECT 
            segment_id,
            segment_name,
            timestamp_utc,
            speed_kmph,
            free_flow_kmph,
            congestion_score,
            current_travel_time,
            free_flow_travel_time,
            lat,
            lon
        FROM processed_traffic_samples
        WHERE timestamp_utc >= NOW() - INTERVAL '%s hours'
        ORDER BY segment_id, timestamp_utc
    """ % hours_back
    
    df = pd.read_sql_query(query, conn)
    conn.close()
    
    return df

def compute_segment_baselines(df: pd.DataFrame) -> pd.DataFrame:
    """
    Compute baseline statistics for each segment
    Used to detect deviations from normal patterns
    """
    baselines = []
    
    for segment_id in df['segment_id'].unique():
        seg_data = df[df['segment_id'] == segment_id].copy()
        
        # Add time features
        seg_data['hour'] = pd.to_datetime(seg_data['timestamp_utc']).dt.hour
        seg_data['day_of_week'] = pd.to_datetime(seg_data['timestamp_utc']).dt.dayofweek
        
        # Compute baselines by hour of day
        for hour in range(24):
            hour_data = seg_data[seg_data['hour'] == hour]
            
            if len(hour_data) > 0:
                baselines.append({
                    'segment_id': segment_id,
                    'segment_name': seg_data['segment_name'].iloc[0],
                    'hour': hour,
                    'mean_speed': hour_data['speed_kmph'].mean(),
                    'std_speed': hour_data['speed_kmph'].std(),
                    'mean_congestion': hour_data['congestion_score'].mean(),
                    'std_congestion': hour_data['congestion_score'].std(),
                    'sample_count': len(hour_data)
                })
    
    return pd.DataFrame(baselines)

def detect_speed_anomalies(df: pd.DataFrame, baselines: pd.DataFrame) -> pd.DataFrame:
    """
    Detect anomalies using statistical methods
    Returns dataframe with anomaly scores
    """
    df = df.copy()
    df['hour'] = pd.to_datetime(df['timestamp_utc']).dt.hour
    
    # Merge with baselines
    df = df.merge(
        baselines[['segment_id', 'hour', 'mean_speed', 'std_speed', 'mean_congestion']],
        on=['segment_id', 'hour'],
        how='left'
    )
    
    # Calculate Z-scores
    df['speed_zscore'] = np.where(
        df['std_speed'] > 0,
        (df['speed_kmph'] - df['mean_speed']) / df['std_speed'],
        0
    )
    
    # Anomaly score (high when speed is much lower than expected)
    df['anomaly_score'] = np.abs(df['speed_zscore'])
    
    # Mark significant anomalies (speed drops > 2 std deviations)
    df['is_anomaly'] = (df['speed_zscore'] < -2.0) | (df['anomaly_score'] > 3.0)
    
    return df

def detect_isolation_forest_anomalies(df: pd.DataFrame) -> pd.DataFrame:
    """
    Use Isolation Forest to detect multivariate anomalies
    """
    if len(df) < 10:
        df['if_anomaly_score'] = 0
        df['is_if_anomaly'] = False
        return df
    
    # Features for anomaly detection
    features = ['speed_kmph', 'congestion_score', 'current_travel_time']
    
    # Prepare feature matrix
    X = df[features].copy()
    X = X.fillna(X.median())
    
    # Scale features
    scaler = StandardScaler()
    X_scaled = scaler.fit_transform(X)
    
    # Train Isolation Forest
    iso_forest = IsolationForest(
        contamination=0.1,  # Expect 10% anomalies
        random_state=42,
        n_estimators=100
    )
    
    # Predict anomalies (-1 = anomaly, 1 = normal)
    predictions = iso_forest.fit_predict(X_scaled)
    scores = iso_forest.score_samples(X_scaled)
    
    df['if_anomaly_score'] = -scores  # Higher = more anomalous
    df['is_if_anomaly'] = predictions == -1
    
    return df

def identify_hotspots(anomalies: pd.DataFrame, min_severity: float = 0.5) -> pd.DataFrame:
    """
    Identify traffic hotspots by clustering anomalies spatially and temporally
    """
    # Filter to recent significant anomalies
    from datetime import timezone
    recent_window = datetime.now(timezone.utc) - timedelta(minutes=30)
    recent_anomalies = anomalies[
        (anomalies['timestamp_utc'] >= recent_window) &
        ((anomalies['is_anomaly']) | (anomalies['is_if_anomaly']))
    ].copy()
    
    if len(recent_anomalies) == 0:
        return pd.DataFrame()
    
    # Spatial clustering using DBSCAN
    coords = recent_anomalies[['lat', 'lon']].values
    
    if len(coords) < 2:
        # Single point - treat as hotspot if severe enough
        if recent_anomalies['anomaly_score'].iloc[0] > 2.0:
            return recent_anomalies[['segment_id', 'segment_name', 'lat', 'lon', 'anomaly_score']]
        return pd.DataFrame()
    
    # Cluster nearby anomalies (eps ~ 0.01 degrees = ~1km)
    clustering = DBSCAN(eps=0.015, min_samples=1).fit(coords)
    recent_anomalies['cluster'] = clustering.labels_
    
    # Aggregate clusters into hotspots
    hotspots = []
    
    for cluster_id in recent_anomalies['cluster'].unique():
        if cluster_id == -1:  # Noise
            continue
        
        cluster_data = recent_anomalies[recent_anomalies['cluster'] == cluster_id]
        
        # Calculate hotspot severity
        avg_anomaly = cluster_data['anomaly_score'].mean()
        max_anomaly = cluster_data['anomaly_score'].max()
        severity_score = (avg_anomaly + max_anomaly) / 2
        
        if severity_score < min_severity:
            continue
        
        # Determine severity level
        if severity_score >= 3.0:
            severity = "Critical"
        elif severity_score >= 2.0:
            severity = "High"
        elif severity_score >= 1.0:
            severity = "Medium"
        else:
            severity = "Low"
        
        hotspots.append({
            'center_lat': cluster_data['lat'].mean(),
            'center_lon': cluster_data['lon'].mean(),
            'affected_segments': cluster_data['segment_id'].unique().tolist(),
            'segment_names': cluster_data['segment_name'].unique().tolist(),
            'severity': severity,
            'anomaly_score': severity_score,
            'detected_at': datetime.now(timezone.utc),
            'status': 'active'
        })
    
    return pd.DataFrame(hotspots)

def save_hotspots_to_db(hotspots: pd.DataFrame):
    """Save identified hotspots to database"""
    if len(hotspots) == 0:
        print("No hotspots detected")
        return
    
    conn = connect_db()
    cursor = conn.cursor()
    
    try:
        # First, mark old hotspots as resolved
        cursor.execute("""
            UPDATE traffic_hotspots 
            SET status = 'resolved', resolved_at = NOW()
            WHERE status = 'active'
            AND detected_at < NOW() - INTERVAL '1 hour'
        """)
        
        # Insert new hotspots
        for _, hotspot in hotspots.iterrows():
            cursor.execute("""
                INSERT INTO traffic_hotspots (
                    hotspot_id,
                    detected_at,
                    status,
                    center_lat,
                    center_lon,
                    affected_segments,
                    severity,
                    anomaly_score
                ) VALUES (
                    gen_random_uuid(),
                    %s, %s, %s, %s, %s, %s, %s
                )
            """, (
                hotspot['detected_at'],
                hotspot['status'],
                float(hotspot['center_lat']),
                float(hotspot['center_lon']),
                hotspot['affected_segments'],
                hotspot['severity'],
                float(hotspot['anomaly_score'])
            ))
        
        conn.commit()
        print(f"[OK] Saved {len(hotspots)} hotspot(s) to database")
        
        # Print details
        for _, hotspot in hotspots.iterrows():
            seg_names = ', '.join(hotspot['segment_names'][:3])
            print(f"  - {hotspot['severity']}: {seg_names} (score: {hotspot['anomaly_score']:.2f})")
        
    except Exception as e:
        conn.rollback()
        print(f"[FAIL] Error saving hotspots: {str(e)}")
    finally:
        cursor.close()
        conn.close()

def save_baselines_to_db(baselines: pd.DataFrame):
    """Save segment baselines to database for reference"""
    if len(baselines) == 0:
        return
    
    conn = connect_db()
    cursor = conn.cursor()
    
    try:
        # Clear old baselines
        cursor.execute("DELETE FROM segment_baselines")
        
        # Insert new baselines
        for _, baseline in baselines.iterrows():
            cursor.execute("""
                INSERT INTO segment_baselines (
                    segment_id,
                    segment_name,
                    hour_of_day,
                    day_of_week,
                    is_weekend,
                    avg_speed,
                    std_speed,
                    median_speed,
                    min_speed,
                    max_speed,
                    avg_congestion,
                    std_congestion,
                    sample_count,
                    last_updated
                ) VALUES (%s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, NOW())
            """, (
                baseline['segment_id'],
                baseline['segment_name'],
                int(baseline['hour']),
                0,  # day_of_week - use 0 as default
                False,  # is_weekend
                float(baseline['mean_speed']),
                float(baseline['std_speed']) if not pd.isna(baseline['std_speed']) else 0.0,
                float(baseline['mean_speed']),  # Use mean as median approximation
                float(baseline['mean_speed']) * 0.7,  # Approximation
                float(baseline['mean_speed']) * 1.3,  # Approximation
                float(baseline['mean_congestion']),
                float(baseline['std_congestion']) if not pd.isna(baseline['std_congestion']) else 0.0,
                int(baseline['sample_count'])
            ))
        
        conn.commit()
        print(f"[OK] Saved baselines for {baselines['segment_id'].nunique()} segment(s)")
        
    except Exception as e:
        conn.rollback()
        print(f"[FAIL] Error saving baselines: {str(e)}")
    finally:
        cursor.close()
        conn.close()

def main():
    """Main anomaly detection pipeline"""
    print("=" * 60)
    print("Traffic Anomaly Detection")
    print("=" * 60)
    
    # Load recent data
    print("\n[1] Loading traffic data...")
    df = load_recent_data(hours_back=24)
    print(f"    Loaded {len(df)} samples from {df['segment_id'].nunique()} segments")
    
    if len(df) < 10:
        print("    [WARN] Not enough data for anomaly detection (need at least 10 samples)")
        return
    
    # Compute baselines
    print("\n[2] Computing segment baselines...")
    baselines = compute_segment_baselines(df)
    print(f"    Computed {len(baselines)} baseline profiles")
    save_baselines_to_db(baselines)
    
    # Detect statistical anomalies
    print("\n[3] Detecting statistical anomalies...")
    df_with_anomalies = detect_speed_anomalies(df, baselines)
    stat_anomalies = df_with_anomalies[df_with_anomalies['is_anomaly']].copy()
    print(f"    Found {len(stat_anomalies)} statistical anomalies")
    
    # Detect Isolation Forest anomalies
    print("\n[4] Running Isolation Forest detection...")
    df_with_if = detect_isolation_forest_anomalies(df_with_anomalies)
    if_anomalies = df_with_if[df_with_if['is_if_anomaly']].copy()
    print(f"    Found {len(if_anomalies)} Isolation Forest anomalies")
    
    # Identify hotspots
    print("\n[5] Identifying traffic hotspots...")
    hotspots = identify_hotspots(df_with_if)
    
    if len(hotspots) > 0:
        print(f"    Identified {len(hotspots)} active hotspot(s)")
        save_hotspots_to_db(hotspots)
    else:
        print("    No significant hotspots detected")
    
    print("\n" + "=" * 60)
    print("Anomaly detection complete")
    print("=" * 60)

if __name__ == "__main__":
    main()
