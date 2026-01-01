# Traffic Data Producer

## TomTom Traffic Flow API Setup

### 1. Get API Key (Free)

1. Go to [TomTom Developer Portal](https://developer.tomtom.com/)
2. Create a free account
3. Create a new app
4. Copy your API key
5. **Free tier includes: 2,500 requests/day**

### 2. Configure API Key

**Option 1: Environment Variable (Recommended)**
```powershell
$env:TOMTOM_API_KEY="your_api_key_here"
```

**Option 2: Edit the file**
Open `tomtom_producer.py` and replace `YOUR_API_KEY_HERE` with your actual key.

### 3. Install Dependencies

```powershell
pip install requests
```

### 4. Run the Producer

```powershell
python producer/tomtom_producer.py
```

### 5. Customize Road Segments

Edit the `ROAD_SEGMENTS` list in `tomtom_producer.py` to monitor your desired locations:

```python
ROAD_SEGMENTS = [
    (latitude, longitude, "Segment_Name"),
    # Add more segments...
]
```

## How It Works

1. **Fetches** real-time traffic data from TomTom API for each road segment
2. **Extracts** key metrics:
   - Current speed (km/h)
   - Free flow speed
   - Congestion level (0-1)
   - Travel times
   - GPS coordinates
3. **Saves** data as JSON files in `data/raw/`
4. **Loops** continuously with rate limiting to respect API limits

## Output Format

Each JSON file contains:
```json
{
  "id": "MG_Road_1234567890",
  "timestamp": "2025-11-23T10:30:00+00:00",
  "segment_name": "MG_Road",
  "current_speed": 25.5,
  "free_flow_speed": 45.0,
  "congestion": 0.43,
  "coordinates": {
    "lat": 12.9716,
    "lon": 77.5946
  }
}
```

## Rate Limiting

- Free tier: 2,500 requests/day
- Default: 10 segments × 5 minute intervals = ~240 cycles/day
- Adjust `wait_time` in the code based on your needs

## Tips

- Start with fewer segments to test
- Monitor API usage in TomTom dashboard
- Increase `wait_time` if you hit rate limits
- Use different zoom levels for different detail levels
