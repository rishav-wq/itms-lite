-- Anomaly detection and hotspot tables

-- Table for detected traffic hotspots/incidents
CREATE TABLE IF NOT EXISTS traffic_hotspots (
  id SERIAL PRIMARY KEY,
  hotspot_id uuid UNIQUE NOT NULL,
  detected_at timestamptz NOT NULL,
  resolved_at timestamptz,
  status text NOT NULL CHECK (status IN ('active', 'resolved', 'false_alarm')),
  
  -- Location info
  center_lat double precision NOT NULL,
  center_lon double precision NOT NULL,
  center_geom geography(Point, 4326),
  affected_segments text[] NOT NULL,
  
  -- Anomaly metrics
  severity text NOT NULL CHECK (severity IN ('low', 'medium', 'high', 'critical')),
  anomaly_score double precision NOT NULL,
  avg_speed_drop double precision NOT NULL,  -- How much below normal
  cluster_size integer NOT NULL,  -- Number of affected points
  
  -- Detection method
  detection_method text NOT NULL,  -- 'zscore', 'isolation_forest', 'dbscan'
  confidence double precision,
  
  -- Duration tracking
  first_seen timestamptz NOT NULL,
  last_updated timestamptz NOT NULL,
  duration_minutes integer,
  
  -- Metadata
  description text,
  alert_sent boolean DEFAULT false,
  notes text,
  
  created_at timestamptz DEFAULT now()
);

-- Indexes
CREATE INDEX IF NOT EXISTS idx_hotspots_status ON traffic_hotspots(status) WHERE status = 'active';
CREATE INDEX IF NOT EXISTS idx_hotspots_detected ON traffic_hotspots(detected_at DESC);
CREATE INDEX IF NOT EXISTS idx_hotspots_geom ON traffic_hotspots USING GIST(center_geom);
CREATE INDEX IF NOT EXISTS idx_hotspots_severity ON traffic_hotspots(severity);

-- Table for anomaly detection history (for analysis)
CREATE TABLE IF NOT EXISTS anomaly_detections (
  id SERIAL PRIMARY KEY,
  timestamp_utc timestamptz NOT NULL,
  segment_id text NOT NULL,
  segment_name text,
  
  -- Anomaly metrics
  is_anomaly boolean NOT NULL,
  anomaly_type text,  -- 'speed_drop', 'pattern_break', 'spatial_cluster'
  anomaly_score double precision,
  zscore double precision,
  
  -- Current vs expected
  current_speed double precision NOT NULL,
  expected_speed double precision,
  speed_deviation double precision,
  current_congestion double precision,
  
  -- Context
  hour_of_day integer,
  is_rush_hour boolean,
  is_weekend boolean,
  
  -- Associated hotspot
  hotspot_id uuid REFERENCES traffic_hotspots(hotspot_id),
  
  created_at timestamptz DEFAULT now()
);

CREATE INDEX IF NOT EXISTS idx_anomalies_timestamp ON anomaly_detections(timestamp_utc DESC);
CREATE INDEX IF NOT EXISTS idx_anomalies_segment ON anomaly_detections(segment_id);
CREATE INDEX IF NOT EXISTS idx_anomalies_hotspot ON anomaly_detections(hotspot_id);
CREATE INDEX IF NOT EXISTS idx_anomalies_is_anomaly ON anomaly_detections(is_anomaly) WHERE is_anomaly = true;

-- View for active hotspots with details
CREATE OR REPLACE VIEW active_hotspots AS
SELECT 
  h.hotspot_id,
  h.detected_at,
  h.center_lat,
  h.center_lon,
  h.affected_segments,
  h.severity,
  h.anomaly_score,
  h.avg_speed_drop,
  h.cluster_size,
  h.duration_minutes,
  h.description,
  ST_AsGeoJSON(h.center_geom::geometry) as geojson,
  COUNT(a.id) as anomaly_count
FROM traffic_hotspots h
LEFT JOIN anomaly_detections a ON a.hotspot_id = h.hotspot_id
WHERE h.status = 'active'
GROUP BY h.hotspot_id, h.detected_at, h.center_lat, h.center_lon, 
         h.affected_segments, h.severity, h.anomaly_score, 
         h.avg_speed_drop, h.cluster_size, h.duration_minutes, 
         h.description, h.center_geom
ORDER BY h.detected_at DESC;

-- Historical statistics table (for baseline comparison)
CREATE TABLE IF NOT EXISTS segment_baselines (
  id SERIAL PRIMARY KEY,
  segment_id text NOT NULL,
  segment_name text,
  
  -- Time context
  hour_of_day integer NOT NULL,
  day_of_week integer NOT NULL,
  is_weekend boolean NOT NULL,
  
  -- Speed statistics
  avg_speed double precision NOT NULL,
  std_speed double precision NOT NULL,
  median_speed double precision NOT NULL,
  min_speed double precision NOT NULL,
  max_speed double precision NOT NULL,
  
  -- Congestion statistics
  avg_congestion double precision NOT NULL,
  std_congestion double precision NOT NULL,
  
  -- Sample info
  sample_count integer NOT NULL,
  last_updated timestamptz NOT NULL,
  
  UNIQUE(segment_id, hour_of_day, day_of_week, is_weekend)
);

CREATE INDEX IF NOT EXISTS idx_baselines_segment ON segment_baselines(segment_id);
CREATE INDEX IF NOT EXISTS idx_baselines_time ON segment_baselines(hour_of_day, day_of_week);

COMMENT ON TABLE traffic_hotspots IS 'Detected traffic incidents and anomaly clusters';
COMMENT ON TABLE anomaly_detections IS 'Individual anomaly detection events for analysis';
COMMENT ON TABLE segment_baselines IS 'Historical baseline statistics for anomaly detection';
