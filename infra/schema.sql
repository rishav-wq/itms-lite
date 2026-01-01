-- ITMS Database Schema
-- Postgres + PostGIS for geospatial traffic data

-- Enable PostGIS extension
CREATE EXTENSION IF NOT EXISTS postgis;

-- Main traffic samples table
CREATE TABLE IF NOT EXISTS processed_traffic_samples (
  id uuid PRIMARY KEY,
  timestamp_utc timestamptz NOT NULL,
  segment_id text NOT NULL,
  segment_name text,
  lat double precision NOT NULL,
  lon double precision NOT NULL,
  speed_kmph double precision NOT NULL,
  free_flow_kmph double precision NOT NULL,
  congestion_score double precision NOT NULL CHECK (congestion_score >= 0 AND congestion_score <= 1),
  current_travel_time integer,
  free_flow_travel_time integer,
  confidence double precision,
  road_closure boolean DEFAULT false,
  geom geography(Point, 4326),
  created_at timestamptz DEFAULT now()
);

-- Indexes for performance
CREATE INDEX IF NOT EXISTS idx_samples_time ON processed_traffic_samples(timestamp_utc DESC);
CREATE INDEX IF NOT EXISTS idx_samples_segment ON processed_traffic_samples(segment_id);
CREATE INDEX IF NOT EXISTS idx_samples_segment_name ON processed_traffic_samples(segment_name);
CREATE INDEX IF NOT EXISTS idx_samples_geom ON processed_traffic_samples USING GIST(geom);
CREATE INDEX IF NOT EXISTS idx_samples_congestion ON processed_traffic_samples(congestion_score);
CREATE INDEX IF NOT EXISTS idx_samples_created ON processed_traffic_samples(created_at DESC);

-- View for recent traffic (last 1 hour)
CREATE OR REPLACE VIEW recent_traffic AS
SELECT 
  id,
  timestamp_utc,
  segment_id,
  segment_name,
  lat,
  lon,
  speed_kmph,
  free_flow_kmph,
  congestion_score,
  CASE 
    WHEN congestion_score < 0.3 THEN 'Low'
    WHEN congestion_score < 0.6 THEN 'Medium'
    ELSE 'High'
  END as congestion_level,
  ST_AsGeoJSON(geom::geometry) as geojson
FROM processed_traffic_samples
WHERE timestamp_utc >= now() - interval '1 hour'
ORDER BY timestamp_utc DESC;

-- View for average congestion by segment (last 24 hours)
CREATE OR REPLACE VIEW segment_stats_24h AS
SELECT 
  segment_name,
  segment_id,
  COUNT(*) as sample_count,
  ROUND(AVG(speed_kmph)::numeric, 2) as avg_speed,
  ROUND(AVG(free_flow_kmph)::numeric, 2) as avg_free_flow,
  ROUND(AVG(congestion_score)::numeric, 3) as avg_congestion,
  MAX(congestion_score) as max_congestion,
  MIN(timestamp_utc) as first_sample,
  MAX(timestamp_utc) as last_sample
FROM processed_traffic_samples
WHERE timestamp_utc >= now() - interval '24 hours'
GROUP BY segment_name, segment_id
ORDER BY avg_congestion DESC;

-- Comments
COMMENT ON TABLE processed_traffic_samples IS 'Real-time traffic data from TomTom API';
COMMENT ON COLUMN processed_traffic_samples.congestion_score IS 'Congestion level 0-1 (0=free flow, 1=fully congested)';
COMMENT ON COLUMN processed_traffic_samples.geom IS 'PostGIS geography point for spatial queries';
