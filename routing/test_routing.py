"""
Test routing service with sample Bangalore coordinates
"""
import requests
import json
from datetime import datetime

BASE_URL = "http://localhost:8001"

# Test coordinates (Bangalore landmarks)
TEST_ROUTES = [
    {
        "name": "MG Road to Koramangala",
        "src": {"lat": 12.9716, "lon": 77.5946},  # MG Road
        "dst": {"lat": 12.9352, "lon": 77.6245}   # Koramangala
    },
    {
        "name": "Whitefield to Indiranagar",
        "src": {"lat": 12.9698, "lon": 77.7499},  # Whitefield
        "dst": {"lat": 12.9784, "lon": 77.6408}   # Indiranagar
    },
    {
        "name": "Airport Road to MG Road",
        "src": {"lat": 13.1986, "lon": 77.7066},  # Airport Road
        "dst": {"lat": 12.9716, "lon": 77.5946}   # MG Road
    },
    {
        "name": "Silk Board to Hebbal",
        "src": {"lat": 12.9176, "lon": 77.6227},  # Silk Board
        "dst": {"lat": 13.0358, "lon": 77.5970}   # Hebbal
    }
]

def print_separator():
    print("\n" + "=" * 70)

def test_health():
    """Test health endpoint"""
    print_separator()
    print("Testing /health endpoint")
    print_separator()
    
    try:
        response = requests.get(f"{BASE_URL}/health")
        response.raise_for_status()
        
        data = response.json()
        print(f"Status: {data['status']}")
        print(f"Graph nodes: {data['graph_nodes']:,}")
        print(f"Graph edges: {data['graph_edges']:,}")
        print(f"Cached predictions: {data['cached_predictions']}")
        
        if data['cache_age_seconds']:
            print(f"Cache age: {data['cache_age_seconds']:.0f} seconds")
        
        return True
        
    except Exception as e:
        print(f"❌ Error: {e}")
        return False

def test_segments():
    """Test segments endpoint"""
    print_separator()
    print("Testing /segments endpoint")
    print_separator()
    
    try:
        response = requests.get(f"{BASE_URL}/segments")
        response.raise_for_status()
        
        segments = response.json()
        print(f"Available segments: {len(segments)}")
        
        for name, coords in list(segments.items())[:3]:
            print(f"  • {name}: ({coords['lat']:.4f}, {coords['lon']:.4f})")
        
        return True
        
    except Exception as e:
        print(f"❌ Error: {e}")
        return False

def test_predictions():
    """Test predictions endpoint"""
    print_separator()
    print("Testing /predictions endpoint")
    print_separator()
    
    try:
        response = requests.get(f"{BASE_URL}/predictions")
        response.raise_for_status()
        
        data = response.json()
        print(f"Predictions count: {data['count']}")
        
        if data['predictions']:
            print("\nSample predictions:")
            for segment_id, pred in list(data['predictions'].items())[:3]:
                print(f"  • {segment_id}: {pred:.3f}")
        
        if data['cache_age_seconds']:
            print(f"\nCache age: {data['cache_age_seconds']:.0f} seconds")
        
        return True
        
    except Exception as e:
        print(f"❌ Error: {e}")
        return False

def test_route(route_info, use_predictions=True):
    """Test route calculation"""
    print_separator()
    print(f"Testing route: {route_info['name']}")
    print(f"Mode: {'With predictions' if use_predictions else 'Base travel times'}")
    print_separator()
    
    try:
        # Build request
        params = {
            "src_lat": route_info['src']['lat'],
            "src_lon": route_info['src']['lon'],
            "dst_lat": route_info['dst']['lat'],
            "dst_lon": route_info['dst']['lon'],
            "use_predictions": use_predictions
        }
        
        print(f"From: ({params['src_lat']:.4f}, {params['src_lon']:.4f})")
        print(f"To:   ({params['dst_lat']:.4f}, {params['dst_lon']:.4f})")
        
        # Make request
        start_time = datetime.now()
        response = requests.get(f"{BASE_URL}/route", params=params)
        response.raise_for_status()
        duration = (datetime.now() - start_time).total_seconds()
        
        data = response.json()
        
        print(f"\n✓ Route calculated in {duration:.2f}s")
        print(f"  Distance: {data['total_distance_m']/1000:.2f} km")
        print(f"  Estimated time: {data['estimated_time_min']:.1f} min ({data['estimated_time_sec']:.0f}s)")
        print(f"  Segments: {data['num_segments']}")
        print(f"  Avg congestion: {data['avg_congestion']:.2%}")
        print(f"  Path nodes: {len(data['path_nodes'])}")
        
        # Show first few coordinates
        if data['path_coords']:
            print(f"\n  First 3 waypoints:")
            for i, (lat, lon) in enumerate(data['path_coords'][:3]):
                print(f"    {i+1}. ({lat:.4f}, {lon:.4f})")
        
        return data
        
    except requests.exceptions.HTTPError as e:
        print(f"❌ HTTP Error: {e}")
        print(f"   Response: {e.response.text}")
        return None
    except Exception as e:
        print(f"❌ Error: {e}")
        return None

def compare_routes(route_info):
    """Compare route with and without predictions"""
    print_separator()
    print(f"COMPARISON: {route_info['name']}")
    print_separator()
    
    print("\n1. Route WITHOUT predictions (base travel times)")
    base_route = test_route(route_info, use_predictions=False)
    
    print("\n2. Route WITH predictions (traffic-aware)")
    pred_route = test_route(route_info, use_predictions=True)
    
    if base_route and pred_route:
        print_separator()
        print("COMPARISON RESULTS")
        print_separator()
        
        time_diff = pred_route['estimated_time_min'] - base_route['estimated_time_min']
        time_pct = (time_diff / base_route['estimated_time_min'] * 100) if base_route['estimated_time_min'] > 0 else 0
        
        print(f"Base time:       {base_route['estimated_time_min']:.1f} min")
        print(f"Predicted time:  {pred_route['estimated_time_min']:.1f} min")
        print(f"Difference:      {time_diff:+.1f} min ({time_pct:+.1f}%)")
        
        if time_diff > 0:
            print(f"\n⚠ Traffic predictions add {time_diff:.1f} min to journey")
        elif time_diff < 0:
            print(f"\n✓ Traffic predictions show {abs(time_diff):.1f} min faster route")
        else:
            print(f"\n→ No significant difference in travel time")

def main():
    """Run all tests"""
    print("\n" + "="*70)
    print(" " * 20 + "ROUTING SERVICE TESTS")
    print("="*70)
    
    # Test basic endpoints
    if not test_health():
        print("\n❌ Service not running. Start with:")
        print("   python serve/routing_server.py")
        return
    
    test_segments()
    test_predictions()
    
    # Test routes
    print("\n" + "="*70)
    print(" " * 25 + "ROUTE TESTS")
    print("="*70)
    
    for route in TEST_ROUTES[:2]:  # Test first 2 routes
        test_route(route, use_predictions=True)
    
    # Compare routes
    print("\n" + "="*70)
    print(" " * 20 + "ROUTE COMPARISON")
    print("="*70)
    
    compare_routes(TEST_ROUTES[0])
    
    print("\n" + "="*70)
    print("All tests completed!")
    print("="*70)
    
    print("\nTry interactive docs at: http://localhost:8001/docs")

if __name__ == "__main__":
    main()
