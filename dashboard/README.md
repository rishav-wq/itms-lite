# Dashboard

Real-time traffic visualization dashboard with heatmap and routing interface.

## Overview

Lightweight web dashboard using Leaflet.js (no API token required) that displays:
- **Traffic Heatmap:** Color-coded congestion visualization
- **Live Predictions:** Real-time segment predictions from ML model
- **Route Planning:** Interactive routing with traffic-aware paths
- **Active Hotspots:** Incident detection and alerts
- **System Status:** Service health monitoring

## Features

### 1. Interactive Map
- **OpenStreetMap tiles** (free, no token required)
- **Congestion heatmap** with gradient overlay
- **Segment markers** with popup details
- **Route visualization** with start/end markers
- **Auto-refresh** every 30 seconds

### 2. Route Planning
- Manual coordinate input (lat/lon)
- 4 pre-configured quick routes
- Distance and time estimates
- Average congestion display
- Clear route functionality

### 3. Live Data
- Polls model server (`/segments` endpoint)
- Polls routing server (`/health`)
- Displays predictions in sidebar
- Updates heatmap dynamically

### 4. Layer Controls
- Toggle heatmap on/off
- Toggle segment markers
- Toggle hotspot alerts
- Interactive legend

## Setup

### Method 1: Simple Python Server (Recommended)

```powershell
# Start dashboard server on port 8080
python dashboard/server.py

# Open browser
start http://localhost:8080
```

### Method 2: Direct File

Simply open `dashboard/index.html` in your browser (Chrome/Firefox/Edge).

**Note:** Some browsers may block cross-origin requests when opening from file://. Use Method 1 for best results.

### Method 3: Using Node.js (Optional)

```bash
# Install http-server globally
npm install -g http-server

# Serve dashboard
cd dashboard
http-server -p 8080 --cors

# Open browser
start http://localhost:8080
```

## Architecture

```
┌─────────────────┐
│   Browser       │
│  (Dashboard)    │
└────────┬────────┘
         │
    ┌────┴─────┐
    ↓          ↓
┌──────────┐ ┌──────────┐
│  Model   │ │ Routing  │
│  Server  │ │  Server  │
│ :8000    │ │ :8001    │
└──────────┘ └──────────┘
```

## API Integration

### Model Server (localhost:8000)

**Endpoints Used:**
- `GET /health` - Server status
- `GET /segments` - All segments with predictions

**Expected Response:**
```json
{
  "segments": {
    "MG_Road": {
      "current_speed": 25.3,
      "free_flow_speed": 40.0,
      "current_congestion": 0.37,
      "predicted_congestion": 0.42,
      "coordinates": {"lat": 12.9716, "lon": 77.5946}
    },
    ...
  }
}
```

### Routing Server (localhost:8001)

**Endpoints Used:**
- `GET /health` - Server status
- `GET /route` - Calculate shortest path

**Parameters:**
- `src_lat`, `src_lon` - Source coordinates
- `dst_lat`, `dst_lon` - Destination coordinates
- `use_predictions` - Use traffic predictions (default: true)

## Color Scheme

### Congestion Levels
- **Green (#00ff88):** Low (0-25%)
- **Yellow (#ffd700):** Medium (25-50%)
- **Orange (#ff8800):** High (50-75%)
- **Red (#ff0000):** Critical (75-100%)

### UI Theme
- **Dark mode** by default
- **Cyan accents** (#00d4ff) for interactive elements
- **Professional color palette** for traffic visualization

## Quick Routes

Pre-configured routes for testing:

1. **MG Road → Koramangala**
   - Start: (12.9716, 77.5946)
   - End: (12.9352, 77.6245)

2. **Whitefield → Indiranagar**
   - Start: (12.9698, 77.7499)
   - End: (12.9784, 77.6408)

3. **Airport → MG Road**
   - Start: (13.1986, 77.7066)
   - End: (12.9716, 77.5946)

4. **Silk Board → Hebbal**
   - Start: (12.9176, 77.6227)
   - End: (13.0358, 77.5970)

## Usage

### Start All Services

```powershell
# Terminal 1: Model server
python serve/model_server.py

# Terminal 2: Routing server
python serve/routing_server.py

# Terminal 3: Dashboard
python dashboard/server.py

# Terminal 4 (optional): Data collection
python run_pipeline.py
```

### Access Dashboard

Open browser: **http://localhost:8080**

### Calculate Route

1. Enter source coordinates (or click quick route)
2. Enter destination coordinates
3. Click "Calculate Route"
4. View route on map with distance/time estimates

### Toggle Layers

Use the layer control buttons to show/hide:
- Heatmap overlay
- Segment markers
- Hotspot alerts

## Configuration

Edit `dashboard/index.html` to customize:

```javascript
const CONFIG = {
    MODEL_SERVER: 'http://localhost:8000',
    ROUTING_SERVER: 'http://localhost:8001',
    REFRESH_INTERVAL: 30000, // 30 seconds
    BANGALORE_CENTER: [12.9716, 77.5946],
    DEFAULT_ZOOM: 12
};
```

## Troubleshooting

### Dashboard shows "Offline" status

**Problem:** Model/routing servers not running

**Solution:**
```powershell
# Start model server
python serve/model_server.py

# Start routing server
python serve/routing_server.py
```

### "Failed to load predictions"

**Problem:** No data in database

**Solution:**
```powershell
# Run data collection
python producer/tomtom_producer.py

# Or run full pipeline
python run_pipeline.py
```

### Route calculation fails

**Problem:** Routing server not initialized or graph not built

**Solution:**
```powershell
# Build graph first
python routing/build_graph.py

# Then start routing server
python serve/routing_server.py
```

### CORS errors

**Problem:** Browser blocking cross-origin requests

**Solution:**
- Use `python dashboard/server.py` instead of opening file directly
- Or use browser flag: `chrome.exe --disable-web-security --user-data-dir=temp`

### Heatmap not showing

**Problem:** No predictions available

**Solution:**
- Wait for data collection (30+ minutes)
- Check `/segments` endpoint: http://localhost:8000/segments
- Verify predictions in database

## Browser Compatibility

- ✅ Chrome/Edge 90+
- ✅ Firefox 88+
- ✅ Safari 14+
- ⚠️ IE not supported

## Performance

- **Initial Load:** ~2-3 seconds
- **Auto-refresh:** 30 seconds (configurable)
- **Route Calculation:** ~200-500ms
- **Memory Usage:** ~50-100 MB

## Future Enhancements

### 1. Real-time Updates (WebSocket)
```javascript
const ws = new WebSocket('ws://localhost:8000/ws');
ws.onmessage = (event) => {
    const data = JSON.parse(event.data);
    updatePredictions(data);
};
```

### 2. Historical Playback
- Time slider to view past predictions
- Animation of traffic patterns
- Comparison with actual data

### 3. Advanced Routing
- Multi-stop routing
- Alternative routes comparison
- ETA updates based on current traffic

### 4. Mobile App
- Progressive Web App (PWA)
- Geolocation for current position
- Push notifications for hotspots

### 5. Analytics Dashboard
- Traffic statistics
- Peak hours analysis
- Segment performance metrics

## Development

### File Structure
```
dashboard/
├── index.html          # Main dashboard (single-page app)
├── server.py           # Python HTTP server
└── README.md           # This file
```

### Adding New Features

**1. Add new API endpoint:**
```javascript
async function fetchNewData() {
    const response = await fetch(`${CONFIG.MODEL_SERVER}/new-endpoint`);
    const data = await response.json();
    // Process data
}
```

**2. Add new map layer:**
```javascript
const newLayer = L.layerGroup();
// Add markers/shapes to layer
newLayer.addTo(map);
```

**3. Add new UI section:**
```html
<div class="section">
    <div class="section-title">New Feature</div>
    <!-- Content here -->
</div>
```

## Screenshots

### Main Dashboard
- Left sidebar with controls and status
- Interactive map with heatmap overlay
- Segment markers with popups
- Route visualization

### Route Planning
- Coordinate input fields
- Quick route buttons
- Route info display (distance, time, congestion)

### Layer Controls
- Toggle buttons for heatmap/segments/hotspots
- Color-coded legend
- Real-time updates

## Credits

- **Leaflet.js** - Interactive map library
- **Leaflet.heat** - Heatmap plugin
- **OpenStreetMap** - Free map tiles
- **FastAPI** - Backend API framework

---

**Start dashboard:** `python dashboard/server.py`

**Open browser:** http://localhost:8080

Enjoy real-time traffic visualization! 🚦
