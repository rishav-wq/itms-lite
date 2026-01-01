"""
Test script for Model Server API
Tests all endpoints and validates responses
"""
import requests
import json
from datetime import datetime

BASE_URL = "http://localhost:8000"

def test_root():
    """Test root endpoint"""
    print("\n1. Testing GET / (API Info)")
    print("-" * 60)
    
    response = requests.get(f"{BASE_URL}/")
    print(f"Status: {response.status_code}")
    print(f"Response: {json.dumps(response.json(), indent=2)}")
    return response.status_code == 200

def test_health():
    """Test health check"""
    print("\n2. Testing GET /health")
    print("-" * 60)
    
    response = requests.get(f"{BASE_URL}/health")
    print(f"Status: {response.status_code}")
    data = response.json()
    print(f"Model Loaded: {data['model_loaded']}")
    if data['model_loaded']:
        print(f"Test RMSE: {data['model_metrics']['test_rmse']:.4f}")
        print(f"Test R²: {data['model_metrics']['test_r2']:.4f}")
    return response.status_code == 200 and data['model_loaded']

def test_segments():
    """Test get all segments"""
    print("\n3. Testing GET /segments")
    print("-" * 60)
    
    response = requests.get(f"{BASE_URL}/segments")
    print(f"Status: {response.status_code}")
    
    if response.status_code == 200:
        segments = response.json()
        print(f"Found {len(segments)} segments")
        
        if segments:
            print("\nSegment Details:")
            for segment in segments[:3]:  # Show first 3
                print(f"\n  {segment['segment_name']}:")
                print(f"    Current Speed: {segment['current_speed']:.1f} km/h")
                print(f"    Current Congestion: {segment['current_congestion']:.2f}")
                print(f"    Predicted Congestion: {segment['predicted_congestion']:.2f}")
                print(f"    Level: {segment['congestion_level']}")
        
        return len(segments) > 0
    
    return False

def test_single_segment():
    """Test get single segment"""
    print("\n4. Testing GET /segment/{segment_id}")
    print("-" * 60)
    
    # First get list of segments
    response = requests.get(f"{BASE_URL}/segments")
    if response.status_code == 200:
        segments = response.json()
        if segments:
            segment_id = segments[0]['segment_id']
            
            # Get single segment
            response = requests.get(f"{BASE_URL}/segment/{segment_id}")
            print(f"Status: {response.status_code}")
            
            if response.status_code == 200:
                segment = response.json()
                print(f"\nSegment: {segment['segment_name']}")
                print(f"Current Congestion: {segment['current_congestion']:.2f}")
                print(f"Predicted Congestion: {segment['predicted_congestion']:.2f}")
                print(f"Congestion Level: {segment['congestion_level']}")
                return True
    
    print("No segments available for testing")
    return False

def test_predict():
    """Test single prediction endpoint"""
    print("\n5. Testing POST /predict")
    print("-" * 60)
    
    # Sample prediction request
    payload = {
        "segment_id": "MG_Road",
        "features": {
            "current_speed": 25.0,
            "current_congestion": 0.5,
            "free_flow_speed": 45.0,
            "lag_1min_speed": 30.0,
            "lag_5min_speed": 35.0,
            "lag_10min_speed": 38.0,
            "lag_15min_speed": 40.0,
            "lag_1min_congestion": 0.45,
            "lag_5min_congestion": 0.4,
            "rolling_mean_5min_speed": 32.0,
            "rolling_mean_15min_speed": 37.0,
            "rolling_std_5min_speed": 5.2,
            "rolling_std_15min_speed": 6.8,
            "speed_change_rate": -0.286,
            "hour_of_day": 8,
            "day_of_week": 0,
            "is_weekend": False,
            "is_rush_hour": True,
            "minute_of_hour": 30,
            "neighbor_mean_speed": 28.0,
            "neighbor_mean_congestion": 0.52
        }
    }
    
    print(f"Request: Predicting for {payload['segment_id']}")
    print(f"  Current Speed: {payload['features']['current_speed']} km/h")
    print(f"  Current Congestion: {payload['features']['current_congestion']}")
    
    response = requests.post(f"{BASE_URL}/predict", json=payload)
    print(f"\nStatus: {response.status_code}")
    
    if response.status_code == 200:
        prediction = response.json()
        print(f"\nPrediction Results:")
        print(f"  Predicted Congestion: {prediction['predicted_congestion']:.3f}")
        print(f"  Congestion Level: {prediction['congestion_level']}")
        print(f"  Confidence: {prediction['confidence']:.2f}")
        print(f"  Timestamp: {prediction['timestamp']}")
        return True
    else:
        print(f"Error: {response.text}")
    
    return False

def test_batch_predict():
    """Test batch prediction endpoint"""
    print("\n6. Testing POST /predict/batch")
    print("-" * 60)
    
    # Sample batch request
    payload = {
        "rows": [
            {
                "current_speed": 25.0, "current_congestion": 0.5,
                "free_flow_speed": 45.0, "lag_5min_speed": 35.0,
                "rolling_mean_15min_speed": 37.0, "hour_of_day": 8,
                "day_of_week": 0, "is_weekend": False, "is_rush_hour": True,
                "minute_of_hour": 30, "lag_1min_speed": 30.0,
                "lag_10min_speed": 38.0, "lag_15min_speed": 40.0,
                "lag_1min_congestion": 0.45, "lag_5min_congestion": 0.4,
                "rolling_mean_5min_speed": 32.0, "rolling_std_5min_speed": 5.2,
                "rolling_std_15min_speed": 6.8, "speed_change_rate": -0.286,
                "neighbor_mean_speed": 28.0, "neighbor_mean_congestion": 0.52
            },
            {
                "current_speed": 45.0, "current_congestion": 0.2,
                "free_flow_speed": 50.0, "lag_5min_speed": 44.0,
                "rolling_mean_15min_speed": 45.0, "hour_of_day": 14,
                "day_of_week": 0, "is_weekend": False, "is_rush_hour": False,
                "minute_of_hour": 15, "lag_1min_speed": 44.0,
                "lag_10min_speed": 45.0, "lag_15min_speed": 46.0,
                "lag_1min_congestion": 0.18, "lag_5min_congestion": 0.19,
                "rolling_mean_5min_speed": 44.5, "rolling_std_5min_speed": 2.1,
                "rolling_std_15min_speed": 3.2, "speed_change_rate": 0.023,
                "neighbor_mean_speed": 43.0, "neighbor_mean_congestion": 0.22
            }
        ]
    }
    
    print(f"Request: Batch prediction for {len(payload['rows'])} samples")
    
    response = requests.post(f"{BASE_URL}/predict/batch", json=payload)
    print(f"Status: {response.status_code}")
    
    if response.status_code == 200:
        result = response.json()
        print(f"\nBatch Results:")
        print(f"  Count: {result['count']}")
        print(f"  Predictions:")
        for i, pred in enumerate(result['predictions']):
            print(f"    Sample {i+1}: {pred:.3f}")
        return True
    else:
        print(f"Error: {response.text}")
    
    return False

def main():
    """Run all tests"""
    print("=" * 60)
    print("ITMS Model Server API Tests")
    print("=" * 60)
    print(f"Testing server at: {BASE_URL}")
    print(f"Time: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}")
    
    tests = [
        ("API Info", test_root),
        ("Health Check", test_health),
        ("Get All Segments", test_segments),
        ("Get Single Segment", test_single_segment),
        ("Single Prediction", test_predict),
        ("Batch Prediction", test_batch_predict),
    ]
    
    results = []
    for name, test_func in tests:
        try:
            passed = test_func()
            results.append((name, passed))
        except requests.exceptions.ConnectionError:
            print(f"\n❌ Connection Error: Is the server running?")
            print(f"   Start server: python serve/model_server.py")
            return
        except Exception as e:
            print(f"\n❌ Test failed with error: {e}")
            results.append((name, False))
    
    # Summary
    print("\n" + "=" * 60)
    print("Test Summary")
    print("=" * 60)
    
    passed = sum(1 for _, result in results if result)
    total = len(results)
    
    for name, result in results:
        icon = "✓" if result else "✗"
        print(f"{icon} {name}")
    
    print(f"\nPassed: {passed}/{total}")
    
    if passed == total:
        print("\n🎉 All tests passed!")
    else:
        print(f"\n⚠️  {total - passed} test(s) failed")

if __name__ == "__main__":
    main()
