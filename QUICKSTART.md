# ITMS Quick Start Guide

Complete Intelligent Traffic Management System - All 8 Phases Implemented

## 🚀 One-Command Startup

```powershell
# Start all services at once
.\start_all.ps1
```

This launches:
- 🤖 Model Server (port 8000)
- 🗺️ Routing Server (port 8001)
- 📊 Dashboard (port 8080)
- 🔄 Data Pipeline
- ⚠️ Anomaly Detector

**Or use the task scheduler for automated operation:**
```powershell
# Start automated scheduler
python tasks/scheduler.py
```

## 📋 System Verification

```powershell
# Check system health
python verify_system.py
```

Shows:
- Database statistics
- Service status
- Data collection progress
- Training readiness
- Recommendations

## 🌐 Access Points

| Service | URL | Description |
|---------|-----|-------------|
| **Dashboard** | http://localhost:8080 | Real-time visualization |
| **Model API** | http://localhost:8000/docs | Prediction endpoints |
| **Routing API** | http://localhost:8001/docs | Traffic-aware routing |

## 🎯 Complete Feature List

### Phase 1: Data Collection ✅
- TomTom API integration
- 10 Bangalore road segments
- 5-minute fetch interval
- JSON storage + PostgreSQL

### Phase 2: Feature Engineering ✅
- 21 engineered features
- Temporal patterns (hour, day, weekend)
- Lag features (5, 10, 15, 20, 25, 30 min)
- Rolling statistics (mean, std, min, max)
- Spatial features (neighbors)
- Target variables (30-min ahead)

### Phase 3: ML Training ✅
- Random Forest model
- Auto-retraining pipeline
- Continuous improvement
- Model versioning

### Phase 4: API Service ✅
- FastAPI with 6 endpoints
- Real-time predictions
- Batch processing
- Interactive docs

### Phase 5: Anomaly Detection ✅
- Z-score detection
- Isolation Forest
- DBSCAN clustering
- Hotspot tracking
- Alert system

### Phase 6: Traffic-Aware Routing ✅
- OSMnx road network
- Dynamic weight updates
- Shortest path calculation
- Congestion consideration

### Phase 7: Web Dashboard ✅
- Interactive Leaflet map
- Real-time heatmap
- Route planning UI
- Live predictions
- System monitoring

### Phase 8: Task Orchestration ✅
- Python-based scheduler
- Automated data collection
- Feature computation tasks
- Anomaly detection tasks
- Model training tasks
- Cross-platform support
- Comprehensive logging

## 📊 Expected Data Timeline

| Time | Data Points | Features | Model Status |
|------|-------------|----------|--------------|
| 30 min | 60 | 60 | Accumulating |
| 1 hour | 120 | 90 | Ready to train |
| 2 hours | 240 | 210 | Training |
| 1 day | 2,880 | 2,850 | High accuracy |
| 1 week | 20,160 | ~20,000 | Production ready |

## 🛠️ Manual Control

### Individual Services

```powershell
# Data Collection
python producer/tomtom_producer.py

# Feature Engineering
python processing/feature_builder.py --continuous

# Model Training
python ml/continuous_training.py

# Anomaly Detection
python processing/anomaly_detector.py --continuous

# Model API
python serve/model_server.py

# Routing API
python serve/routing_server.py

# Dashboard
python dashboard/server.py
```

### Database Operations

```powershell
# Check raw data
$env:PGPASSWORD='postgres'
& "C:\Program Files\PostgreSQL\17\bin\psql.exe" -U postgres -d itms_db -c "SELECT COUNT(*) FROM processed_traffic_samples;"

# Check features
& "C:\Program Files\PostgreSQL\17\bin\psql.exe" -U postgres -d itms_db -c "SELECT COUNT(*) FROM training_features WHERE target_congestion_30min IS NOT NULL;"

# Check hotspots
& "C:\Program Files\PostgreSQL\17\bin\psql.exe" -U postgres -d itms_db -c "SELECT * FROM active_hotspots;"
```

## 🎮 Dashboard Usage

### View Traffic Heatmap
1. Open http://localhost:8080
2. Heatmap shows congestion (green=low, red=high)
3. Auto-refreshes every 30s

### Plan Route
1. Enter source coordinates
2. Enter destination coordinates
3. Click "Calculate Route"
4. View distance, time, congestion

### Use Quick Routes
- Click pre-configured route buttons
- Compares traffic-aware vs base route
- Shows time savings/penalties

### Toggle Layers
- **Heatmap:** Congestion overlay
- **Segments:** Individual segment markers
- **Hotspots:** Incident alerts

## 🔧 Troubleshooting

### Services won't start
```powershell
# Check if ports are in use
netstat -ano | findstr "8000 8001 8080"

# Kill existing processes
Stop-Process -Id <PID>
```

### No data appearing
```powershell
# Verify TomTom API key
python -c "from dotenv import load_dotenv; import os; load_dotenv('.env.example'); print(os.getenv('TOMTOM_API_KEY'))"

# Test producer manually
python producer/tomtom_producer.py
```

### Database connection errors
```powershell
# Check PostgreSQL service
Get-Service postgresql-x64-17

# Restart if needed
Restart-Service postgresql-x64-17
```

### Model not training
- Need 50+ samples with targets
- Requires 30+ minutes of continuous data
- Check: `python verify_system.py`

### Routing fails
```powershell
# Build road graph
python routing/build_graph.py

# Verify graph exists
Test-Path routing/bangalore.graphml
```

## 📈 Monitoring & Logs

### Check System Status
```powershell
python verify_system.py
```

### View Service Logs
- Each service runs in separate window
- Check respective PowerShell window
- Logs show real-time activity

### Database Stats
```powershell
# Run verification
python verify_system.py

# Or query directly
$env:PGPASSWORD='postgres'
& "C:\Program Files\PostgreSQL\17\bin\psql.exe" -U postgres -d itms_db -c "
SELECT 
    (SELECT COUNT(*) FROM processed_traffic_samples) as raw_samples,
    (SELECT COUNT(*) FROM training_features) as features,
    (SELECT COUNT(*) FROM training_features WHERE target_congestion_30min IS NOT NULL) as with_targets,
    (SELECT COUNT(*) FROM traffic_hotspots WHERE status='active') as active_hotspots;
"
```

## 🛑 Shutdown

```powershell
# Stop all services
.\stop_all.ps1

# Or manually close PowerShell windows
```

## 🎓 Learning Resources

### Documentation
- `README.md` - Main documentation
- `producer/README.md` - Data collection
- `processing/README.md` - Feature engineering
- `ml/README.md` - ML training
- `serve/README.md` - API services
- `routing/README.md` - Routing service
- `dashboard/README.md` - Dashboard usage

### Test Scripts
- `verify_system.py` - System health check
- `routing/test_routing.py` - Routing tests
- `serve/test_api.py` - API tests

## 🚀 Production Deployment

### Requirements
- PostgreSQL with PostGIS
- Python 3.10+
- 4+ GB RAM
- 10+ GB storage

### Cloud Deployment
1. **Database:** AWS RDS PostgreSQL + PostGIS
2. **Services:** Docker containers on ECS/EKS
3. **Frontend:** S3 + CloudFront
4. **Monitoring:** CloudWatch/Datadog

### Scaling
- Horizontal: Multiple producer instances
- Vertical: Larger database instance
- Caching: Redis for predictions
- CDN: CloudFlare for dashboard

## 📞 Support

If issues persist:
1. Run `python verify_system.py`
2. Check individual service logs
3. Verify database connectivity
4. Ensure all dependencies installed

---

**System Status:** All 7 phases complete ✅

**Ready for:** Production deployment, further development, research

**Next Steps:** Let it run, collect data, monitor accuracy, deploy to cloud
