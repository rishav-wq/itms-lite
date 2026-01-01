# FastAPI Prediction Service

## 🎯 What This Does

Serves your trained ML model via REST API - any application can request traffic predictions!

## 📡 API Endpoints

### 1. **`GET /`** - API Information
Shows available endpoints and documentation

### 2. **`GET /health`** - Health Check
Check if model is loaded and working
```json
{
  "status": "healthy",
  "model_loaded": true,
  "model_metrics": {
    "test_rmse": 0.0823,
    "test_r2": 0.8543
  }
}
```

### 3. **`POST /predict`** - Single Prediction
Predict congestion for one segment

**Request:**
```json
{
  "segment_id": "MG_Road",
  "features": {
    "current_speed": 25.0,
    "current_congestion": 0.5,
    "free_flow_speed": 45.0,
    "lag_5min_speed": 35.0,
    "rolling_mean_15min_speed": 40.0,
    "hour_of_day": 8,
    "day_of_week": 0,
    "is_weekend": false,
    "is_rush_hour": true,
    "minute_of_hour": 30
  }
}
```

**Response:**
```json
{
  "segment_id": "MG_Road",
  "predicted_congestion": 0.78,
  "congestion_level": "High",
  "confidence": 0.85,
  "timestamp": "2025-11-23T12:30:00"
}
```

### 4. **`POST /predict/batch`** - Batch Predictions
Predict for multiple segments at once

**Request:**
```json
{
  "rows": [
    {"current_speed": 25, "lag_5min_speed": 35, ...},
    {"current_speed": 40, "lag_5min_speed": 42, ...}
  ]
}
```

**Response:**
```json
{
  "predictions": [0.78, 0.42],
  "count": 2
}
```

### 5. **`GET /segments`** - All Segments
Get current status and predictions for all monitored segments

**Response:**
```json
[
  {
    "segment_id": "MG_Road",
    "segment_name": "MG_Road",
    "current_speed": 25.0,
    "current_congestion": 0.5,
    "predicted_congestion": 0.78,
    "congestion_level": "High",
    "timestamp": "2025-11-23T12:30:00"
  },
  ...
]
```

### 6. **`GET /segment/{segment_id}`** - Single Segment
Get status and prediction for specific segment

## 🚀 Running the Server

### Start Server
```powershell
# From project root
python serve/model_server.py

# Or with uvicorn directly
uvicorn serve.model_server:app --reload --port 8000
```

Server will start on: `http://localhost:8000`

### Access Documentation
Open browser: `http://localhost:8000/docs`

FastAPI provides **interactive documentation** where you can:
- See all endpoints
- Try them directly in browser
- View request/response schemas

## 🧪 Testing the API

### Using PowerShell (curl)

**Health Check:**
```powershell
curl http://localhost:8000/health
```

**Get All Segments:**
```powershell
curl http://localhost:8000/segments
```

**Single Prediction:**
```powershell
$body = @{
    segment_id = "MG_Road"
    features = @{
        current_speed = 25.0
        current_congestion = 0.5
        free_flow_speed = 45.0
        lag_5min_speed = 35.0
        rolling_mean_15min_speed = 40.0
        hour_of_day = 8
        day_of_week = 0
        is_weekend = $false
        is_rush_hour = $true
        minute_of_hour = 30
        lag_1min_speed = 30.0
        lag_10min_speed = 38.0
        lag_15min_speed = 40.0
        lag_1min_congestion = 0.45
        lag_5min_congestion = 0.4
        rolling_mean_5min_speed = 32.0
        rolling_std_5min_speed = 5.2
        rolling_std_15min_speed = 6.8
        speed_change_rate = -0.286
        neighbor_mean_speed = 28.0
        neighbor_mean_congestion = 0.52
    }
} | ConvertTo-Json

Invoke-RestMethod -Uri "http://localhost:8000/predict" -Method POST -Body $body -ContentType "application/json"
```

### Using Python

```python
import requests

# Health check
response = requests.get("http://localhost:8000/health")
print(response.json())

# Get all segments
response = requests.get("http://localhost:8000/segments")
segments = response.json()
for segment in segments:
    print(f"{segment['segment_name']}: {segment['predicted_congestion']:.2f}")

# Single prediction
payload = {
    "segment_id": "MG_Road",
    "features": {
        "current_speed": 25.0,
        "current_congestion": 0.5,
        "free_flow_speed": 45.0,
        "lag_5min_speed": 35.0,
        "rolling_mean_15min_speed": 40.0,
        "hour_of_day": 8,
        "day_of_week": 0,
        "is_weekend": False,
        "is_rush_hour": True,
        "minute_of_hour": 30,
        # ... other features
    }
}

response = requests.post("http://localhost:8000/predict", json=payload)
prediction = response.json()
print(f"Predicted congestion: {prediction['predicted_congestion']:.2f}")
print(f"Level: {prediction['congestion_level']}")
```

## 💡 Real-World Usage Examples

### 1. Mobile Navigation App
```javascript
// User asks: "Will there be traffic on MG Road?"
fetch('http://your-server:8000/segment/MG_Road')
  .then(r => r.json())
  .then(data => {
    if (data.predicted_congestion > 0.6) {
      showAlert("Heavy traffic expected in 30 min!");
    }
  });
```

### 2. Dashboard Widget
```javascript
// Show all segment predictions on map
fetch('http://your-server:8000/segments')
  .then(r => r.json())
  .then(segments => {
    segments.forEach(segment => {
      addMarkerToMap(segment.segment_id, {
        color: getColorByCongestion(segment.predicted_congestion),
        popup: `${segment.segment_name}: ${segment.congestion_level}`
      });
    });
  });
```

### 3. Alert System
```python
import requests
import time

while True:
    response = requests.get("http://localhost:8000/segments")
    segments = response.json()
    
    for segment in segments:
        if segment['predicted_congestion'] > 0.75:
            send_alert(f"Heavy congestion predicted on {segment['segment_name']}")
    
    time.sleep(300)  # Check every 5 minutes
```

### 4. Route Optimization
```python
def get_best_route(start, end, alternative_routes):
    best_route = None
    min_congestion = 1.0
    
    for route in alternative_routes:
        total_congestion = 0
        for segment_id in route.segments:
            response = requests.get(f"http://localhost:8000/segment/{segment_id}")
            prediction = response.json()
            total_congestion += prediction['predicted_congestion']
        
        avg_congestion = total_congestion / len(route.segments)
        if avg_congestion < min_congestion:
            min_congestion = avg_congestion
            best_route = route
    
    return best_route
```

## 🔒 Security Considerations

For production:

1. **Add API Keys:**
```python
from fastapi import Security, HTTPException
from fastapi.security.api_key import APIKeyHeader

API_KEY = "your-secret-key"
api_key_header = APIKeyHeader(name="X-API-Key")

async def get_api_key(api_key: str = Security(api_key_header)):
    if api_key != API_KEY:
        raise HTTPException(status_code=403, detail="Invalid API Key")
    return api_key

@app.get("/segments", dependencies=[Security(get_api_key)])
async def get_all_segments():
    ...
```

2. **Rate Limiting:**
```python
from slowapi import Limiter
from slowapi.util import get_remote_address

limiter = Limiter(key_func=get_remote_address)

@app.get("/predict")
@limiter.limit("10/minute")
async def predict(...):
    ...
```

3. **HTTPS:** Use reverse proxy (nginx) with SSL certificate

## 📊 Performance

- **Latency:** ~10-50ms per prediction
- **Throughput:** 100+ req/sec (single worker)
- **Memory:** ~200MB (model + FastAPI)

## 🐛 Troubleshooting

**"Model not loaded" error:**
- Train model first: `python ml/train_rf.py`
- Check model file exists: `ml/models/rf_30min.pkl`

**Database connection error:**
- Verify PostgreSQL is running
- Check credentials in `.env.example`

**Port already in use:**
```powershell
# Change port
uvicorn serve.model_server:app --port 8001
```

## 🚀 Deployment

### Docker
```dockerfile
FROM python:3.10
WORKDIR /app
COPY requirements.txt .
RUN pip install -r requirements.txt
COPY . .
CMD ["uvicorn", "serve.model_server:app", "--host", "0.0.0.0", "--port", "8000"]
```

### Cloud Deployment
- **Heroku:** `Procfile` with `web: uvicorn serve.model_server:app`
- **AWS Lambda:** Use Mangum adapter
- **Google Cloud Run:** Containerize and deploy
- **Azure App Service:** Deploy as web app

## 📈 Next Steps

1. **Build frontend** - Web dashboard consuming this API
2. **Add more endpoints** - Historical predictions, statistics
3. **Monitoring** - Add logging, metrics (Prometheus)
4. **Caching** - Cache predictions for 1-2 minutes
5. **WebSocket** - Real-time streaming predictions
