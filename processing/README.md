# Feature Engineering for Traffic Prediction

## 📊 What This Does

Transforms raw traffic data into ML-ready features that capture patterns for predicting future congestion.

## 🎯 Feature Categories

### 1. **Temporal Features** (When?)
Captures time-based patterns:

- `hour_of_day` (0-23): Rush hours behave differently
- `day_of_week` (0-6): Monday traffic ≠ Sunday traffic
- `is_weekend` (boolean): Weekend vs weekday patterns
- `is_rush_hour` (boolean): Peak hours (7-10 AM, 5-8 PM)
- `minute_of_hour` (0-59): Fine-grained time info

**Why?** Traffic patterns repeat by time - morning rush, lunch, evening rush, night.

### 2. **Lag Features** (What happened recently?)
Historical values at different time offsets:

- `lag_1min_speed`: Speed 1 minute ago
- `lag_5min_speed`: Speed 5 minutes ago
- `lag_10min_speed`: Speed 10 minutes ago
- `lag_15min_speed`: Speed 15 minutes ago
- `lag_1min_congestion`: Congestion 1 minute ago
- `lag_5min_congestion`: Congestion 5 minutes ago

**Why?** If speed was 60→50→40→25, we can see congestion is building.

### 3. **Rolling Statistics** (What's the trend?)
Statistical aggregations over time windows:

- `rolling_mean_5min_speed`: Average speed over last 5 min
- `rolling_mean_15min_speed`: Average speed over last 15 min
- `rolling_std_5min_speed`: Speed variability (stable vs chaotic)
- `rolling_std_15min_speed`: Longer-term variability
- `speed_change_rate`: Percentage change in speed over 5 min

**Why?** Trends matter more than single points. Steady decline indicates building congestion.

### 4. **Spatial Features** (What's happening nearby?)
Aggregations from neighboring road segments:

- `neighbor_mean_speed`: Average speed on other segments
- `neighbor_mean_congestion`: Average congestion nearby

**Why?** Congestion spreads. If all nearby roads are slow, it affects this segment.

### 5. **Target Variable** (What we predict)
Future values for supervised learning:

- `target_speed_30min`: Speed 30 minutes in future
- `target_congestion_30min`: **PRIMARY TARGET** - Congestion 30 min ahead

**Why?** ML model learns to predict this based on all the features above.

## 🔄 How It Works

```
Raw Data (speed, time, location)
         ↓
Feature Computation:
  1. For each segment at each timestamp:
     - Look back 15 minutes → compute lags & rolling stats
     - Extract hour/day → temporal features
     - Look at neighbors → spatial features
     - Look forward 30 min → target variable
         ↓
Training Features Table (ML-ready dataset)
```

## 💾 Database Schema

**Input:** `processed_traffic_samples` (raw data)
**Output:** `training_features` (engineered features)

View ML-ready data:
```sql
SELECT * FROM ml_ready_features 
WHERE target_congestion_30min IS NOT NULL
LIMIT 10;
```

## 🚀 Usage

### One-time Feature Building

Process last 24 hours:
```powershell
python processing/feature_builder.py --hours 24
```

Process last 2 hours:
```powershell
python processing/feature_builder.py --hours 2
```

### Continuous Mode (Recommended)

Automatically compute features every 5 minutes:
```powershell
python processing/feature_builder.py --continuous --interval 300
```

## 📈 Example: Before vs After

**Before (Raw Data):**
```
timestamp: 2025-11-23 08:00:00
segment: MG_Road
speed: 25 km/h
```

**After (Engineered Features):**
```
timestamp: 2025-11-23 08:00:00
segment: MG_Road
current_speed: 25
lag_1min_speed: 30
lag_5min_speed: 40
lag_15min_speed: 55
rolling_mean_5min: 35.5
rolling_std_5min: 8.2
speed_change_rate: -0.375  (37.5% drop!)
hour_of_day: 8
day_of_week: 0 (Monday)
is_weekend: False
is_rush_hour: True
neighbor_mean_speed: 28
target_congestion_30min: 0.75  ← What we predict!
```

**Insight:** Speed dropped from 55→25 during Monday morning rush hour, with high variance. Model can learn this pattern indicates heavy congestion ahead.

## 🔍 Feature Quality Checks

After building features, verify:

```powershell
# Check how many complete training samples
$env:PGPASSWORD='postgres'
psql -U postgres -d itms_db -c "SELECT COUNT(*) FROM ml_ready_features;"

# View sample features
psql -U postgres -d itms_db -c "SELECT segment_name, current_speed, lag_5min_speed, rolling_mean_15min_speed, target_congestion_30min FROM ml_ready_features LIMIT 5;"

# Check feature completeness
psql -U postgres -d itms_db -c "
SELECT 
  COUNT(*) as total,
  COUNT(target_congestion_30min) as with_target,
  COUNT(lag_5min_speed) as with_lags
FROM training_features;"
```

## ⏱️ Recommended Workflow

1. **Let data accumulate** (run producer + ingestion for 1-2 hours)
2. **Build initial features:**
   ```powershell
   python processing/feature_builder.py --hours 2
   ```
3. **Start continuous feature building:**
   ```powershell
   python processing/feature_builder.py --continuous
   ```
4. **Wait for sufficient training data** (aim for 500+ complete samples)
5. **Proceed to Phase 3** (ML model training)

## 🎓 Why These Features Matter

**Bad Model (Raw Data Only):**
- Input: Just current speed
- Prediction: Random guess

**Good Model (Engineered Features):**
- Input: Historical trends + time patterns + spatial context
- Prediction: Accurate 30-min forecast

The difference between 50% accuracy and 90% accuracy is usually better features, not better algorithms!
