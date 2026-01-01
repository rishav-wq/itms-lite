"""
TomTom Traffic Flow API Producer
Fetches real-time traffic data and stores as JSON files
"""
import json
import time
import requests
from datetime import datetime, timezone
from pathlib import Path
import os

# Configuration
API_KEY = os.getenv("TOMTOM_API_KEY", "YOUR_API_KEY_HERE")
OUTPUT_DIR = Path(__file__).parent.parent / "data" / "raw"
OUTPUT_DIR.mkdir(parents=True, exist_ok=True)

# Define road segments to monitor (Bangalore example)
# Format: (lat, lon, name)
ROAD_SEGMENTS = [
    (12.9716, 77.5946, "MG_Road"),
    (12.9352, 77.6245, "Whitefield_Road"),
    (13.0358, 77.5970, "Hebbal"),
    (12.9279, 77.6271, "Marathahalli"),
    (12.9698, 77.7499, "Airport_Road"),
    (12.9141, 77.6411, "Silk_Board"),
    (12.9698, 77.5996, "Indiranagar"),
    (12.9538, 77.6910, "Koramangala"),
    (13.0097, 77.5513, "Yeshwanthpur"),
    (12.9298, 77.6848, "HSR_Layout"),
]

def fetch_traffic_flow(lat, lon, zoom=15):
    """
    Fetch traffic flow data from TomTom API
    
    Args:
        lat: Latitude
        lon: Longitude
        zoom: Zoom level (10-22, affects detail level)
    
    Returns:
        dict: Traffic flow data or None if request fails
    """
    base_url = f"https://api.tomtom.com/traffic/services/4/flowSegmentData/absolute/{zoom}/json"
    
    params = {
        "key": API_KEY,
        "point": f"{lat},{lon}",
        "unit": "KMPH"
    }
    
    try:
        response = requests.get(base_url, params=params, timeout=10)
        response.raise_for_status()
        return response.json()
    except requests.exceptions.RequestException as e:
        print(f"Error fetching data for ({lat}, {lon}): {e}")
        return None

def process_and_save(data, segment_name):
    """
    Process TomTom response and save to JSON file
    
    Args:
        data: Raw API response
        segment_name: Name identifier for the segment
    """
    if not data or "flowSegmentData" not in data:
        print(f"No valid data for {segment_name}")
        return
    
    flow_data = data["flowSegmentData"]
    
    # Extract key traffic metrics
    processed = {
        "id": f"{segment_name}_{int(time.time())}",
        "timestamp": datetime.now(timezone.utc).isoformat(),
        "segment_name": segment_name,
        "current_speed": flow_data.get("currentSpeed", 0),
        "free_flow_speed": flow_data.get("freeFlowSpeed", 0),
        "current_travel_time": flow_data.get("currentTravelTime", 0),
        "free_flow_travel_time": flow_data.get("freeFlowTravelTime", 0),
        "confidence": flow_data.get("confidence", 0),
        "coordinates": {
            "lat": flow_data["coordinates"]["coordinate"][0]["latitude"],
            "lon": flow_data["coordinates"]["coordinate"][0]["longitude"]
        },
        "road_closure": flow_data.get("roadClosure", False),
        # Calculate congestion level (0 = free flow, 1 = fully congested)
        "congestion": 0 if flow_data.get("freeFlowSpeed", 1) == 0 
                     else max(0, min(1, 1 - flow_data.get("currentSpeed", 0) / flow_data.get("freeFlowSpeed", 1)))
    }
    
    # Save to file
    timestamp_str = datetime.now().strftime("%Y%m%d_%H%M%S")
    filename = OUTPUT_DIR / f"{segment_name}_{timestamp_str}.json"
    
    with open(filename, 'w') as f:
        json.dump(processed, f, indent=2)
    
    print(f"[OK] Saved: {filename.name} | Speed: {processed['current_speed']:.1f} km/h | Congestion: {processed['congestion']:.2f}")

def fetch_all_segments():
    """Fetch traffic data for all segments once"""
    if API_KEY == "YOUR_API_KEY_HERE":
        print("\n⚠️  WARNING: Please set your TomTom API key!")
        return
    
    print(f"Fetching data for {len(ROAD_SEGMENTS)} segments...")
    for lat, lon, name in ROAD_SEGMENTS:
        data = fetch_traffic_flow(lat, lon)
        if data:
            process_and_save(data, name)
        time.sleep(1)  # Rate limiting

def main():
    """
    Main loop to fetch traffic data for all segments
    """
    print(f"TomTom Traffic Producer Started")
    print(f"Output directory: {OUTPUT_DIR}")
    print(f"Monitoring {len(ROAD_SEGMENTS)} road segments")
    print(f"API Key configured: {'Yes' if API_KEY != 'YOUR_API_KEY_HERE' else 'NO - Please set TOMTOM_API_KEY'}")
    print("-" * 60)
    
    if API_KEY == "YOUR_API_KEY_HERE":
        print("\n⚠️  WARNING: Please set your TomTom API key!")
        print("   Option 1: Set environment variable: TOMTOM_API_KEY=your_key")
        print("   Option 2: Edit this file and replace YOUR_API_KEY_HERE")
        print("\n   Get free API key at: https://developer.tomtom.com/\n")
        return
    
    iteration = 0
    while True:
        iteration += 1
        print(f"\n[Iteration {iteration}] {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}")
        
        for lat, lon, name in ROAD_SEGMENTS:
            data = fetch_traffic_flow(lat, lon)
            if data:
                process_and_save(data, name)
            time.sleep(1)  # Rate limiting between requests
        
        # Wait before next full cycle (adjust based on your needs)
        # TomTom free tier: 2,500 requests/day
        # With 10 segments: 2,500/10 = 250 cycles/day = ~5-6 min between cycles
        wait_time = 300  # 5 minutes
        print(f"\nWaiting {wait_time}s before next cycle...")
        time.sleep(wait_time)

if __name__ == "__main__":
    import argparse
    
    parser = argparse.ArgumentParser(description="TomTom traffic data producer")
    parser.add_argument("--once", action="store_true", help="Run once and exit")
    args = parser.parse_args()
    
    try:
        if args.once:
            # Run single cycle
            print("Running single data collection cycle...")
            fetch_all_segments()
            print("Single cycle complete")
        else:
            # Continuous mode
            main()
    except KeyboardInterrupt:
        print("\n\nProducer stopped by user")
    except Exception as e:
        print(f"\n❌ Error: {e}")
