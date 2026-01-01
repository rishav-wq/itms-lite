"""
ITMS System Verification Script
Tests all components and provides system health report
"""
import requests
import psycopg2
import os
from pathlib import Path
from datetime import datetime
from dotenv import load_dotenv
import time

load_dotenv(Path(__file__).parent / ".env.example")

# Configuration
DB_CONFIG = {
    "host": os.getenv("DB_HOST", "localhost"),
    "port": int(os.getenv("DB_PORT", 5432)),
    "database": os.getenv("DB_NAME", "itms_db"),
    "user": os.getenv("DB_USER", "postgres"),
    "password": os.getenv("DB_PASSWORD", "postgres")
}

MODEL_SERVER = "http://localhost:8000"
ROUTING_SERVER = "http://localhost:8001"
DASHBOARD_SERVER = "http://localhost:8080"

def print_header(text):
    """Print formatted header"""
    print("\n" + "=" * 70)
    print(f"  {text}")
    print("=" * 70)

def print_section(text):
    """Print section header"""
    print(f"\n{text}")
    print("-" * 70)

def test_database():
    """Test database connection and data"""
    print_section("📊 Database Tests")
    
    try:
        conn = psycopg2.connect(**DB_CONFIG)
        cursor = conn.cursor()
        print("✓ Database connection successful")
        
        # Test PostGIS
        cursor.execute("SELECT PostGIS_version();")
        version = cursor.fetchone()[0]
        print(f"✓ PostGIS version: {version}")
        
        # Count raw samples
        cursor.execute("SELECT COUNT(*) FROM processed_traffic_samples;")
        raw_count = cursor.fetchone()[0]
        print(f"✓ Raw traffic samples: {raw_count:,}")
        
        # Count features
        cursor.execute("SELECT COUNT(*) FROM training_features;")
        feature_count = cursor.fetchone()[0]
        print(f"✓ Training features: {feature_count:,}")
        
        # Count with targets
        cursor.execute("SELECT COUNT(*) FROM training_features WHERE target_congestion_30min IS NOT NULL;")
        target_count = cursor.fetchone()[0]
        print(f"✓ Features with targets: {target_count:,}")
        
        # Check segments
        cursor.execute("SELECT COUNT(DISTINCT segment_id) FROM processed_traffic_samples;")
        segment_count = cursor.fetchone()[0]
        print(f"✓ Monitored segments: {segment_count}")
        
        # Check anomaly tables
        cursor.execute("SELECT COUNT(*) FROM traffic_hotspots;")
        hotspot_count = cursor.fetchone()[0]
        print(f"✓ Traffic hotspots: {hotspot_count}")
        
        cursor.close()
        conn.close()
        
        return True, {
            'raw_samples': raw_count,
            'features': feature_count,
            'with_targets': target_count,
            'segments': segment_count,
            'hotspots': hotspot_count
        }
        
    except Exception as e:
        print(f"❌ Database error: {e}")
        return False, {}

def test_model_server():
    """Test model server"""
    print_section("🤖 Model Server Tests")
    
    try:
        # Health check
        response = requests.get(f"{MODEL_SERVER}/health", timeout=5)
        if response.ok:
            data = response.json()
            print(f"✓ Model server online")
            print(f"  Status: {data.get('status', 'unknown')}")
            
            if 'model_loaded' in data:
                print(f"  Model loaded: {data['model_loaded']}")
            
            # Test segments endpoint
            response = requests.get(f"{MODEL_SERVER}/segments", timeout=5)
            if response.ok:
                segments = response.json()
                print(f"✓ Segments endpoint: {len(segments.get('segments', {}))} segments")
            
            return True
        else:
            print(f"❌ Model server returned: {response.status_code}")
            return False
            
    except requests.exceptions.ConnectionError:
        print("❌ Model server not running")
        print("   Start with: python serve/model_server.py")
        return False
    except Exception as e:
        print(f"❌ Model server error: {e}")
        return False

def test_routing_server():
    """Test routing server"""
    print_section("🗺️  Routing Server Tests")
    
    try:
        # Health check
        response = requests.get(f"{ROUTING_SERVER}/health", timeout=5)
        if response.ok:
            data = response.json()
            print(f"✓ Routing server online")
            print(f"  Status: {data.get('status', 'unknown')}")
            
            if 'graph_nodes' in data:
                print(f"  Graph nodes: {data['graph_nodes']:,}")
                print(f"  Graph edges: {data['graph_edges']:,}")
            
            # Check if graph exists
            graph_path = Path(__file__).parent / "routing" / "bangalore.graphml"
            if graph_path.exists():
                size_mb = graph_path.stat().st_size / (1024 * 1024)
                print(f"✓ Road graph file: {size_mb:.2f} MB")
            else:
                print("⚠ Road graph not built yet")
                print("   Build with: python routing/build_graph.py")
            
            # Test simple route
            response = requests.get(
                f"{ROUTING_SERVER}/route",
                params={
                    'src_lat': 12.9716,
                    'src_lon': 77.5946,
                    'dst_lat': 12.9352,
                    'dst_lon': 77.6245,
                    'use_predictions': False
                },
                timeout=10
            )
            
            if response.ok:
                route = response.json()
                print(f"✓ Route calculation working")
                print(f"  Distance: {route['total_distance_m']/1000:.2f} km")
                print(f"  Time: {route['estimated_time_min']:.1f} min")
            
            return True
            
    except requests.exceptions.ConnectionError:
        print("❌ Routing server not running")
        print("   Start with: python serve/routing_server.py")
        return False
    except Exception as e:
        print(f"❌ Routing server error: {e}")
        return False

def test_dashboard():
    """Test dashboard server"""
    print_section("📊 Dashboard Tests")
    
    try:
        response = requests.get(DASHBOARD_SERVER, timeout=5)
        if response.ok:
            print("✓ Dashboard server online")
            print(f"  URL: {DASHBOARD_SERVER}")
            return True
        else:
            print(f"❌ Dashboard returned: {response.status_code}")
            return False
            
    except requests.exceptions.ConnectionError:
        print("❌ Dashboard not running")
        print("   Start with: python dashboard/server.py")
        return False
    except Exception as e:
        print(f"❌ Dashboard error: {e}")
        return False

def check_files():
    """Check important files exist"""
    print_section("📁 File System Checks")
    
    important_files = [
        ("Config", ".env.example"),
        ("Data Producer", "producer/tomtom_producer.py"),
        ("Feature Builder", "processing/feature_builder.py"),
        ("Model Trainer", "ml/train_rf.py"),
        ("Model Server", "serve/model_server.py"),
        ("Routing Server", "serve/routing_server.py"),
        ("Dashboard", "dashboard/index.html"),
        ("Schema (Main)", "infra/schema.sql"),
        ("Schema (Features)", "infra/schema_features.sql"),
        ("Schema (Anomaly)", "infra/schema_anomaly.sql")
    ]
    
    all_exist = True
    for name, filepath in important_files:
        path = Path(__file__).parent / filepath
        if path.exists():
            print(f"✓ {name}: {filepath}")
        else:
            print(f"❌ Missing: {filepath}")
            all_exist = False
    
    return all_exist

def generate_report(db_stats, model_ok, routing_ok, dashboard_ok):
    """Generate system health report"""
    print_header("📋 SYSTEM HEALTH REPORT")
    
    # Overall status
    all_ok = all([model_ok, routing_ok, dashboard_ok])
    
    if all_ok:
        print("\n✅ All services operational!")
    else:
        print("\n⚠️  Some services need attention")
    
    # Data status
    print_section("Data Collection Status")
    
    raw = db_stats.get('raw_samples', 0)
    features = db_stats.get('features', 0)
    targets = db_stats.get('with_targets', 0)
    
    if raw >= 50:
        print(f"✅ Sufficient raw data: {raw:,} samples")
    elif raw >= 20:
        print(f"⚠️  Collecting data: {raw:,} samples (need 50+)")
    else:
        print(f"❌ Need more data: {raw:,} samples (need 50+)")
    
    if targets >= 50:
        print(f"✅ Ready for training: {targets:,} samples with targets")
    elif targets > 0:
        print(f"⚠️  Accumulating targets: {targets:,} (need 50+)")
    else:
        print(f"ℹ️  No targets yet (need 30+ min of continuous data)")
    
    # Model status
    print_section("Model Training Status")
    
    model_path = Path(__file__).parent / "ml" / "models"
    if model_path.exists():
        models = list(model_path.glob("*.pkl"))
        if models:
            latest = max(models, key=lambda p: p.stat().st_mtime)
            age = (datetime.now().timestamp() - latest.stat().st_mtime) / 3600
            print(f"✅ Model found: {latest.name}")
            print(f"   Age: {age:.1f} hours")
        else:
            print("ℹ️  No trained model yet")
            print("   Will train automatically when 50+ samples available")
    
    # Service URLs
    print_section("Service Access Points")
    
    if model_ok:
        print(f"✅ Model API:    {MODEL_SERVER}/docs")
    else:
        print(f"❌ Model API:    Offline")
    
    if routing_ok:
        print(f"✅ Routing API:  {ROUTING_SERVER}/docs")
    else:
        print(f"❌ Routing API:  Offline")
    
    if dashboard_ok:
        print(f"✅ Dashboard:    {DASHBOARD_SERVER}")
    else:
        print(f"❌ Dashboard:    Offline")
    
    # Recommendations
    print_section("📌 Recommendations")
    
    if not all_ok:
        print("\n🔧 Start missing services:")
        if not model_ok:
            print("   python serve/model_server.py")
        if not routing_ok:
            print("   python serve/routing_server.py")
        if not dashboard_ok:
            print("   python dashboard/server.py")
    
    if raw < 50:
        print("\n⏳ Collect more data:")
        print("   python producer/tomtom_producer.py")
        print("   (Let run for 30-60 minutes)")
    
    if targets == 0:
        print("\n⏳ Wait for target variables:")
        print("   Need 30+ minutes of continuous data")
        print("   Run: python processing/feature_builder.py --continuous")
    
    if all_ok and targets >= 50:
        print("\n🎉 System ready for production use!")
        print("   • All services online")
        print("   • Sufficient training data")
        print("   • Model training active")

def main():
    """Run all tests"""
    print_header("ITMS SYSTEM VERIFICATION")
    print(f"\nTime: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}")
    
    # File checks
    files_ok = check_files()
    
    # Database tests
    db_ok, db_stats = test_database()
    
    # Service tests
    model_ok = test_model_server()
    routing_ok = test_routing_server()
    dashboard_ok = test_dashboard()
    
    # Generate report
    generate_report(db_stats, model_ok, routing_ok, dashboard_ok)
    
    print("\n" + "=" * 70)
    print("Verification complete!")
    print("=" * 70 + "\n")

if __name__ == "__main__":
    main()
