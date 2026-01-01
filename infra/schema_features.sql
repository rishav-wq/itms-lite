-- Training features table for ML
-- Stores engineered features with historical context and target variable

CREATE TABLE IF NOT EXISTS training_features (
  id SERIAL PRIMARY KEY,
  timestamp_utc timestamptz NOT NULL,
  segment_id text NOT NULL,
  segment_name text NOT NULL,
  
  -- Current state
  current_speed double precision NOT NULL,
  current_congestion double precision NOT NULL,
  free_flow_speed double precision NOT NULL,
  
  -- Lag features (historical values)
  lag_1min_speed double precision,
  lag_5min_speed double precision,
  lag_10min_speed double precision,
  lag_15min_speed double precision,
  lag_1min_congestion double precision,
  lag_5min_congestion double precision,
  
  -- Rolling statistics (trend features)
  rolling_mean_5min_speed double precision,
  rolling_mean_15min_speed double precision,
  rolling_std_5min_speed double precision,
  rolling_std_15min_speed double precision,
  speed_change_rate double precision,  -- (current - lag_5) / lag_5
  
  -- Temporal features
  hour_of_day integer NOT NULL,
  day_of_week integer NOT NULL,  -- 0=Monday, 6=Sunday
  is_weekend boolean NOT NULL,
  is_rush_hour boolean NOT NULL,  -- 7-10 AM or 5-8 PM
  minute_of_hour integer NOT NULL,
  
  -- Spatial features (neighboring segments)
  neighbor_mean_speed double precision,
  neighbor_mean_congestion double precision,
  
  -- Target variable (what we predict)
  target_speed_30min double precision,  -- Speed 30 minutes in future
  target_congestion_30min double precision,  -- Congestion 30 minutes in future
  
  -- Metadata
  created_at timestamptz DEFAULT now(),
  
  -- Ensure we don't duplicate features for same time/segment
  UNIQUE(timestamp_utc, segment_id)
);

-- Indexes for efficient querying
CREATE INDEX IF NOT EXISTS idx_training_timestamp ON training_features(timestamp_utc DESC);
CREATE INDEX IF NOT EXISTS idx_training_segment ON training_features(segment_id);
CREATE INDEX IF NOT EXISTS idx_training_segment_time ON training_features(segment_id, timestamp_utc DESC);
CREATE INDEX IF NOT EXISTS idx_training_target ON training_features(target_congestion_30min) WHERE target_congestion_30min IS NOT NULL;

-- View for ready-to-train data (only rows with target values)
CREATE OR REPLACE VIEW ml_ready_features AS
SELECT 
  id,
  timestamp_utc,
  segment_id,
  segment_name,
  current_speed,
  current_congestion,
  free_flow_speed,
  lag_1min_speed,
  lag_5min_speed,
  lag_10min_speed,
  lag_15min_speed,
  lag_1min_congestion,
  lag_5min_congestion,
  rolling_mean_5min_speed,
  rolling_mean_15min_speed,
  rolling_std_5min_speed,
  rolling_std_15min_speed,
  speed_change_rate,
  hour_of_day,
  day_of_week,
  is_weekend,
  is_rush_hour,
  minute_of_hour,
  neighbor_mean_speed,
  neighbor_mean_congestion,
  target_congestion_30min as target
FROM training_features
WHERE target_congestion_30min IS NOT NULL  -- Only complete training examples
  AND lag_1min_speed IS NOT NULL           -- Ensure we have lag features
ORDER BY timestamp_utc DESC;

COMMENT ON TABLE training_features IS 'Engineered features for traffic congestion prediction ML models';
COMMENT ON COLUMN training_features.target_congestion_30min IS 'Target variable: congestion score 30 minutes in the future';
