# ITMS-Lite: Intelligent Traffic Management System

Real-time traffic congestion prediction system using machine learning.

## 🎯 What It Does

1. **Collects** real-time traffic data from TomTom API
2. **Stores** data in PostgreSQL with PostGIS
3. **Engineers** features (lags, trends, temporal patterns)
4. **Trains** ML models to predict congestion 30 minutes ahead
5. **Serves** predictions via REST API
6. **Detects** traffic anomalies and hotspots
7. **Routes** vehicles using traffic-aware paths
8. **Visualizes** real-time data in web dashboard
9. **Orchestrates** tasks with automated scheduling

## 🏗️ Architecture

```
        ┌─────────────────────────────────────────────────┐
        │          Task Scheduler (Phase 8)               │
        │  Orchestrates: Data → Features → ML → Alerts   │
        └─────────────────┬───────────────────────────────┘
                          │
        ┌─────────────────┴───────────────────────────────┐
        │                                                  │
        ↓                                                  ↓
TomTom API → Producer → Ingestion → PostgreSQL      Services
                                          ↓              ↓
                                   Raw Traffic      ┌──────────┐
                                          ↓          │ Model API│
                              Feature Engineering   │ Routing  │
                                          ↓          │ Dashboard│
                               Training Features    └──────────┘
                                          ↓
                           Continuous ML Training
                                          ↓
                          Predictions + Anomalies
```

## 📁 Project Structure

```
itms-lite/
├── data/
│   ├── raw/                 # JSON files from TomTom
│   └── processed/           # Processed files
├── infra/                   # Database setup
│   ├── schema.sql          # Main schema
│   ├── schema_features.sql # Feature table
│   ├── schema_anomaly.sql  # Anomaly detection
│   └── init_db.py          # Database initialization
├── producer/                # Data collection
│   └── tomtom_producer.py  # TomTom API fetcher
├── ingestion/               # Data ingestion
│   └── load_raw_to_db.py   # JSON → PostgreSQL
├── processing/              # Feature engineering & anomaly detection
│   ├── feature_builder.py  # Feature computation
│   └── anomaly_detector.py # Hotspot detection (Phase 5)
├── ml/                      # Machine learning
│   ├── train_rf.py         # Model training
│   ├── continuous_training.py  # Auto-retraining
│   └── models/             # Saved models
├── serve/                   # API services
│   ├── model_server.py     # Prediction API (Phase 4)
│   └── routing_server.py   # Traffic-aware routing (Phase 6)
├── routing/                 # Road network & routing
│   ├── build_graph.py      # Download OSM network (Phase 6)
│   ├── test_routing.py     # Routing tests
│   └── bangalore.graphml   # Road graph (generated)
├── dashboard/               # Web dashboard (Phase 7)
│   ├── index.html          # Real-time visualization
│   └── server.py           # Dashboard HTTP server
├── tasks/                   # Task scheduling (Phase 8)
│   ├── scheduler.py        # Python-based scheduler
│   ├── fetch_and_load.sh   # Data collection task
│   ├── run_inference.sh    # Feature computation task
│   ├── detect_hotspots.sh  # Anomaly detection task
│   ├── train_model.sh      # ML training task
│   └── *.ps1               # Windows PowerShell versions
└── run_pipeline.py          # Master orchestrator
```

## 🚀 Quick Start

### 1. Prerequisites

- Python 3.10+
- PostgreSQL 17 with PostGIS
- TomTom API key (free tier: 2,500 requests/day)

### 2. Installation

```powershell
# Clone/navigate to project
cd itms-lite

# Create virtual environment
python -m venv .venv
.venv\Scripts\activate

# Install dependencies
pip install -r requirements.txt
```

### 3. Configuration

```powershell
# Copy and edit .env.example
cp .env.example .env

# Add your credentials:
# - TOMTOM_API_KEY=your_key_here
# - DB_PASSWORD=your_postgres_password
```

### 4. Initialize Database

```powershell
# Create database and schema
python infra/init_db.py

# Create feature table
$env:PGPASSWORD='postgres'
& "C:\Program Files\PostgreSQL\17\bin\psql.exe" -U postgres -d itms_db -f infra/schema_features.sql
```

### 5. Run Complete Pipeline

**Option A: All-in-One (Recommended)**
```powershell
python run_pipeline.py
```

This starts everything:
- ✅ Traffic data producer
- ✅ Data ingestion
- ✅ Feature engineering
- ✅ Auto-retraining (starts after 10 min)

**Option B: Manual Control**
```powershell
# Terminal 1: Data Producer
python producer/tomtom_producer.py

# Terminal 2: Ingestion
python ingestion/load_raw_to_db.py --continuous

# Terminal 3: Feature Builder
python processing/feature_builder.py --continuous

# Terminal 4: Continuous Training (after ~30 min)
python ml/continuous_training.py
```

## 🔄 How Auto-Retraining Works

1. **Initial Training** - Waits for 50+ samples (≈30-60 minutes)
2. **Trains baseline model** - Random Forest with 100 trees
3. **Monitors new data** - Checks every 5-10 minutes
4. **Retrains when:**
   - 20+ new samples accumulated
   - Model can learn new patterns
5. **Evaluates new model** - Compares RMSE with old model
6. **Updates if better** - Replaces model if ≥2% improvement
7. **Repeat** - Continuously improves over time!

### Benefits:
- ✅ Model stays current with latest patterns
- ✅ Adapts to changing traffic conditions
- ✅ No manual intervention needed
- ✅ Always uses best-performing model

## 📊 Monitoring

### Check Data Collection
```powershell
# Count raw samples
$env:PGPASSWORD='postgres'
psql -U postgres -d itms_db -c "SELECT COUNT(*) FROM processed_traffic_samples;"

# View latest data
psql -U postgres -d itms_db -c "SELECT segment_name, speed_kmph, timestamp_utc FROM processed_traffic_samples ORDER BY timestamp_utc DESC LIMIT 10;"
```

### Check Feature Engineering
```powershell
# Count features
psql -U postgres -d itms_db -c "SELECT COUNT(*) FROM training_features;"

# Count ML-ready samples
psql -U postgres -d itms_db -c "SELECT COUNT(*) FROM ml_ready_features;"
```

### Check Model Performance
```powershell
# View model metadata
python -c "from ml.train_rf import load_model; import json; _, m = load_model(); print(json.dumps(m['metrics'], indent=2))"
```

## 🎓 Understanding the System

### Phase 1: Data Collection ✅
- **What:** Fetch real-time traffic from TomTom every 5 min
- **Why:** Need current conditions to predict future
- **Output:** JSON files with speed, congestion, location

### Phase 2: Feature Engineering ✅
- **What:** Transform raw data into ML features
- **Why:** ML needs patterns, not just raw numbers
- **Features:**
  - Temporal: hour, day, weekend, rush hour
  - Historical: lags (1,5,10,15 min ago)
  - Statistical: rolling means, std deviation
  - Spatial: nearby segment speeds
  - Target: congestion 30 min ahead
- **Output:** ML-ready dataset with 21 features

### Phase 3: Machine Learning ✅
- **What:** Train Random Forest to predict congestion
- **Why:** Learn patterns like "speed drop + rush hour = congestion"
- **Model:** 100 decision trees voting together
- **Evaluation:** RMSE, MAE, R² scores
- **Auto-retrain:** Improves automatically with new data
- **Output:** Trained model predicting 30-min congestion

### Phase 4: Serving (Next)
- **What:** FastAPI to serve predictions
- **Why:** Real-time forecasts via REST API
- **Output:** `/predict` endpoint for apps

### Phase 5: Dashboard (Next)
- **What:** Web dashboard with Mapbox/Leaflet
- **Why:** Visualize predictions on map
- **Output:** Interactive traffic forecast map

## 📈 Performance Expectations

### After 1 Hour:
- ~12 data cycles (every 5 min)
- ~120 raw samples (10 segments × 12 cycles)
- ~60 feature rows with targets
- **Can train initial model** ✅

### After 1 Day:
- ~288 data cycles
- ~2,880 raw samples
- ~2,000+ ML-ready samples
- **Model accuracy: 75-85% R²** 📊

### After 1 Week:
- ~2,000 data cycles
- ~20,000 raw samples
- **Model accuracy: 85-90% R²** 🎯
- Captures weekly patterns

## 🛠️ Troubleshooting

**No data appearing?**
- Check TomTom API key in `.env.example`
- Verify producer is running: `ps aux | grep tomtom_producer`

**Database connection errors?**
- Check PostgreSQL is running: `Get-Service postgresql-x64-17`
- Verify credentials in `.env.example`

**Model not training?**
- Need 50+ samples with targets (30+ min of data)
- Check: `SELECT COUNT(*) FROM ml_ready_features;`
- Run feature builder: `python processing/feature_builder.py`

**Low model accuracy?**
- Need more data (wait longer)
- Check feature quality
- Verify target variable exists

## 🌐 Phase 4-7: Advanced Features

### Phase 4: API Service (FastAPI)
```powershell
# Start prediction API on port 8000
python serve/model_server.py

# Test endpoints
curl http://localhost:8000/health
curl http://localhost:8000/predict?segment_id=MG_Road
```

**Endpoints:**
- `/health` - Service status
- `/predict` - Single segment prediction
- `/predict/batch` - Batch predictions
- `/segments` - All segments with predictions

### Phase 5: Anomaly Detection
```powershell
# Run anomaly detection (single run)
python processing/anomaly_detector.py

# Continuous monitoring (every 5 min)
python processing/anomaly_detector.py --continuous --interval 300
```

**Features:**
- Z-score anomaly detection
- Isolation Forest pattern analysis
- DBSCAN spatial clustering
- Automatic hotspot creation
- Alert system (console + extensible)

### Phase 6: Traffic-Aware Routing
```powershell
# 1. Build Bangalore road network (run once)
python routing/build_graph.py

# 2. Start routing server on port 8001
python serve/routing_server.py

# 3. Test routing
python routing/test_routing.py
```

**Features:**
- OSMnx road network (50k+ nodes, 100k+ edges)
- Dynamic weight updates based on predictions
- Shortest path with congestion consideration
- Route comparison (with/without predictions)

### Phase 7: Web Dashboard
```powershell
# Start dashboard server on port 8080
python dashboard/server.py

# Open in browser
start http://localhost:8080
```

**Features:**
- Interactive Leaflet map with OpenStreetMap
- Real-time congestion heatmap
- Live segment predictions
- Route planning interface
- Quick route buttons
- System status monitoring
- Auto-refresh every 30s

### Phase 8: Task Orchestration
```powershell
# Option 1: Python Scheduler (Recommended)
python tasks/scheduler.py

# Option 2: Manual task execution
.\tasks\fetch_and_load.ps1     # Fetch data
.\tasks\run_inference.ps1       # Compute features
.\tasks\detect_hotspots.ps1     # Detect anomalies
.\tasks\train_model.ps1         # Check training

# Option 3: Windows Task Scheduler
# See tasks/README.md for setup

# Option 4: Linux/Mac Cron
# See tasks/README.md for crontab entries
```

**Features:**
- Automated data collection every 5 minutes
- Feature computation every 5 minutes
- Hotspot detection every 5 minutes
- Model training check every 30 minutes
- Cross-platform support (Python/PowerShell/Bash)
- Comprehensive logging
- Error handling and retries

### Complete System (All Services)
```powershell
# Terminal 1: Task Scheduler (automates data pipeline)
python tasks/scheduler.py

# Terminal 2: Model Server
python serve/model_server.py

# Terminal 3: Routing Server
python serve/routing_server.py

# Terminal 4: Dashboard
python dashboard/server.py
```

**Access Points:**
- 📊 Dashboard: http://localhost:8080
- 🤖 Model API: http://localhost:8000/docs
- 🗺️ Routing API: http://localhost:8001/docs

**Or use the all-in-one launcher:**
```powershell
.\start_all.ps1
```

## 📚 Documentation

- `README.md` - Main documentation (this file)
- `QUICKSTART.md` - Quick reference guide
- `producer/README.md` - Data collection guide
- `ingestion/README.md` - Database ingestion
- `processing/README.md` - Feature engineering details
- `ml/README.md` - ML training guide
- `serve/README.md` - API service documentation
- `routing/README.md` - Routing service guide
- `dashboard/README.md` - Dashboard usage
- `tasks/README.md` - Task scheduling and orchestration

## 🤝 Contributing

This is a learning project. Feel free to:
- Add more traffic sources (Google, HERE)
- Implement LSTM models
- Add weather data integration
- Build prediction API
- Create dashboard

## 📄 License

MIT License - Free to use and modify
