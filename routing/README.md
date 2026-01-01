# Routing Service

Dynamic traffic-aware routing using OSMnx and NetworkX with real-time congestion predictions.

## Overview

The routing service provides shortest path calculations that consider predicted traffic congestion. Edge weights are dynamically updated based on ML model predictions, allowing the system to route around anticipated congestion.

## Components

### 1. Graph Builder (`routing/build_graph.py`)

Downloads Bangalore road network from OpenStreetMap and saves as GraphML.

**Features:**
- Downloads drive network using OSMnx
- Adds speed and travel time attributes
- Saves to `routing/bangalore.graphml`
- ~50k+ nodes, 100k+ edges

**Usage:**
```powershell
# Build graph (run once, takes 5-10 minutes)
python routing/build_graph.py
```

**Output:**
- `routing/bangalore.graphml` - Road network graph file
- Graph statistics (nodes, edges, average degree)

### 2. Routing Server (`serve/routing_server.py`)

FastAPI service for traffic-aware routing.

**Features:**
- Load Bangalore road graph
- Fetch predictions from database
- Map segment predictions to OSM edges
- Update edge weights dynamically
- Calculate shortest paths with NetworkX
- 5-minute prediction cache

**Weight Calculation:**
```python
runtime_weight = base_travel_time * (1 + 1.5 * predicted_congestion)

# Examples:
# congestion = 0.0 → 1.0x (no delay)
# congestion = 0.5 → 1.75x (75% slower)
# congestion = 1.0 → 2.5x (2.5x slower)
```

**Segment-to-OSM Mapping:**
- Maps 10 monitored segments to nearest OSM edges
- Uses spatial proximity (nearest node + connected edges)
- Applies predictions to surrounding road network

**Usage:**
```powershell
# Start routing server on port 8001
python serve/routing_server.py

# Or with uvicorn
uvicorn serve.routing_server:app --host 0.0.0.0 --port 8001 --reload
```

### 3. Test Script (`routing/test_routing.py`)

Comprehensive testing of routing service.

**Tests:**
- Health check
- Segment listing
- Prediction caching
- Route calculation
- Comparison (with/without predictions)

**Usage:**
```powershell
# Run all tests
python routing/test_routing.py
```

## API Endpoints

### `GET /`
Root endpoint with service info.

**Response:**
```json
{
  "service": "ITMS Routing Service",
  "version": "1.0.0",
  "status": "running",
  "graph_loaded": true,
  "cached_predictions": 10
}
```

### `GET /health`
Health check with graph statistics.

**Response:**
```json
{
  "status": "healthy",
  "graph_nodes": 50000,
  "graph_edges": 100000,
  "cached_predictions": 10,
  "cache_age_seconds": 120
}
```

### `GET /route`
Calculate shortest path (GET version for browser testing).

**Parameters:**
- `src_lat` (float): Source latitude
- `src_lon` (float): Source longitude
- `dst_lat` (float): Destination latitude
- `dst_lon` (float): Destination longitude
- `use_predictions` (bool): Use traffic predictions (default: true)

**Example:**
```bash
curl "http://localhost:8001/route?src_lat=12.9716&src_lon=77.5946&dst_lat=12.9352&dst_lon=77.6245"
```

**Response:**
```json
{
  "path_nodes": [123, 456, 789, ...],
  "path_coords": [[12.9716, 77.5946], [12.9700, 77.5950], ...],
  "total_distance_m": 8500.0,
  "estimated_time_sec": 1200.0,
  "estimated_time_min": 20.0,
  "num_segments": 45,
  "avg_congestion": 0.35,
  "used_predictions": true
}
```

### `POST /route`
Calculate shortest path (POST version with request body).

**Request Body:**
```json
{
  "src_lat": 12.9716,
  "src_lon": 77.5946,
  "dst_lat": 12.9352,
  "dst_lon": 77.6245,
  "use_predictions": true
}
```

**Response:** Same as GET version

### `GET /segments`
List monitored segments with coordinates.

**Response:**
```json
{
  "MG_Road": {"lat": 12.9716, "lon": 77.5946},
  "Whitefield_Road": {"lat": 12.9698, "lon": 77.7499},
  ...
}
```

### `GET /predictions`
Get cached predictions.

**Response:**
```json
{
  "predictions": {
    "MG_Road": 0.65,
    "Silk_Board": 0.82,
    ...
  },
  "count": 10,
  "cache_age_seconds": 180
}
```

### `POST /refresh-predictions`
Force refresh prediction cache.

**Response:**
```json
{
  "status": "refreshed",
  "predictions_count": 10,
  "timestamp": "2025-11-24T10:30:00"
}
```

## Example Usage

### Python Client

```python
import requests

# Calculate route
response = requests.get("http://localhost:8001/route", params={
    "src_lat": 12.9716,
    "src_lon": 77.5946,
    "dst_lat": 12.9352,
    "dst_lon": 77.6245,
    "use_predictions": True
})

route = response.json()
print(f"Distance: {route['total_distance_m']/1000:.2f} km")
print(f"Time: {route['estimated_time_min']:.1f} min")
print(f"Congestion: {route['avg_congestion']:.1%}")
```

### JavaScript/Fetch

```javascript
fetch('http://localhost:8001/route?src_lat=12.9716&src_lon=77.5946&dst_lat=12.9352&dst_lon=77.6245')
  .then(res => res.json())
  .then(route => {
    console.log(`Distance: ${route.total_distance_m/1000} km`);
    console.log(`Time: ${route.estimated_time_min} min`);
  });
```

### cURL

```bash
# Simple route
curl "http://localhost:8001/route?src_lat=12.9716&src_lon=77.5946&dst_lat=12.9352&dst_lon=77.6245"

# Route without predictions
curl "http://localhost:8001/route?src_lat=12.9716&src_lon=77.5946&dst_lat=12.9352&dst_lon=77.6245&use_predictions=false"

# Refresh predictions
curl -X POST "http://localhost:8001/refresh-predictions"
```

## Architecture

```
┌─────────────────┐
│   Client App    │
└────────┬────────┘
         │ HTTP
         ↓
┌─────────────────┐
│ Routing Server  │ ← Load Graph (bangalore.graphml)
│   (FastAPI)     │
└────────┬────────┘
         │
    ┌────┴────┐
    ↓         ↓
┌────────┐ ┌──────────┐
│Database│ │ NetworkX │
│(Preds) │ │ (Dijkstra)│
└────────┘ └──────────┘
```

## Performance

- **Graph Loading:** ~5-10 seconds on startup
- **Route Calculation:** ~50-200ms per request
- **Cache TTL:** 5 minutes (configurable)
- **Typical Response:** <500ms including prediction fetch

## Limitations & Future Improvements

### Current Limitations

1. **Segment Mapping:** Simplified spatial matching
   - Uses nearest node + connected edges
   - May miss some road segments
   
2. **Prediction Coverage:** Only 10 monitored segments
   - Most edges use base travel times
   - Limited real-time data

3. **Graph Size:** Full Bangalore network is large
   - 100k+ edges, 50k+ nodes
   - Consider bounding box for production

### Future Enhancements

1. **Better Segment Mapping:**
   ```python
   # Use spatial joins with PostGIS
   SELECT osm_id FROM osm_edges
   WHERE ST_DWithin(geom, segment_geom, 500)
   ```

2. **Live Traffic Integration:**
   - Fetch TomTom flow data for all edges
   - Update predictions every minute
   - Real-time weight updates

3. **Alternative Routes:**
   ```python
   # K-shortest paths
   paths = list(nx.shortest_simple_paths(G, src, dst, k=3))
   ```

4. **Turn Restrictions:**
   ```python
   # Load turn restrictions from OSM
   G = ox.graph_from_place(..., custom_filter='["highway"]')
   ```

5. **Route Optimization:**
   - Multi-stop routing (TSP)
   - Time-dependent routing (historical patterns)
   - Vehicle-specific routing (truck, bike, etc.)

6. **Visualization:**
   - Map display with Folium/Leaflet
   - Congestion heatmap overlay
   - Route comparison UI

## Troubleshooting

### Graph file not found
```powershell
# Build the graph first
python routing/build_graph.py
```

### No predictions available
```powershell
# Run data collection pipeline
python run_pipeline.py

# Wait 30+ minutes for training data
# Or check predictions manually
python -c "from serve.routing_server import get_predictions_from_db; print(get_predictions_from_db())"
```

### Route calculation slow
- Reduce graph size (use bounding box)
- Enable graph caching
- Use bidirectional Dijkstra

### OSMnx download fails
```powershell
# Check internet connection
# Try smaller area first
python -c "import osmnx as ox; G = ox.graph_from_point((12.9716, 77.5946), dist=1000, network_type='drive')"
```

## Interactive API Documentation

Once the server is running, visit:
- **Swagger UI:** http://localhost:8001/docs
- **ReDoc:** http://localhost:8001/redoc

Test all endpoints directly in the browser!

## Integration with Other Services

### With Model Server (port 8000)
```python
# Get predictions from model server
predictions = requests.get("http://localhost:8000/predictions").json()

# Update routing weights
requests.post("http://localhost:8001/refresh-predictions")
```

### With Anomaly Detection
```python
# Avoid hotspots in routing
hotspots = get_active_hotspots()
for hotspot in hotspots:
    # Increase weights for affected segments
    for segment in hotspot['affected_segments']:
        increase_segment_weight(segment, multiplier=3.0)
```

## Configuration

Edit `serve/routing_server.py`:

```python
# Cache settings
CACHE_TTL_SECONDS = 300  # 5 minutes

# Weight calculation
runtime_weight = base_time * (1 + CONGESTION_MULTIPLIER * congestion)
CONGESTION_MULTIPLIER = 1.5  # Adjust impact

# DBSCAN spatial clustering
DBSCAN_EPS = 0.01  # ~1km radius
```

## Testing

```powershell
# Unit tests
pytest routing/test_routing.py

# Load test
locust -f routing/load_test.py --host http://localhost:8001

# Manual test
python routing/test_routing.py
```

---

**Next Steps:**
1. Build graph: `python routing/build_graph.py`
2. Start server: `python serve/routing_server.py`
3. Run tests: `python routing/test_routing.py`
4. Try interactive docs: http://localhost:8001/docs
