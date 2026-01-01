"""
Routing Service with Runtime-Weighted Shortest Paths
Uses predicted congestion to adjust edge weights dynamically
"""
import osmnx as ox
import networkx as nx
from fastapi import FastAPI, HTTPException, Query
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel
from typing import List, Dict, Optional, Tuple
import os
from pathlib import Path
from datetime import datetime
import psycopg2
import json
from dotenv import load_dotenv

load_dotenv(Path(__file__).parent.parent / ".env.example")

# Database config
DB_CONFIG = {
    "host": os.getenv("DB_HOST", "localhost"),
    "port": int(os.getenv("DB_PORT", 5432)),
    "database": os.getenv("DB_NAME", "itms_db"),
    "user": os.getenv("DB_USER", "postgres"),
    "password": os.getenv("DB_PASSWORD", "postgres")
}

# Initialize FastAPI
app = FastAPI(
    title="ITMS Routing Service",
    description="Dynamic routing with real-time traffic predictions",
    version="1.0.0"
)

# CORS
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Global graph variable
G = None
# Graph file path
GRAPH_PATH = Path(__file__).parent.parent / "routing" / "bangalore.graphml"

# Prediction cache
prediction_cache = {}
cache_timestamp = None
CACHE_TTL_SECONDS = 300  # 5 minutes

class RouteRequest(BaseModel):
    """Route request model"""
    src_lat: float
    src_lon: float
    dst_lat: float
    dst_lon: float
    use_predictions: bool = True

class RouteResponse(BaseModel):
    """Route response model"""
    path_nodes: List[int]
    path_coords: List[Tuple[float, float]]
    total_distance_m: float
    estimated_time_sec: float
    estimated_time_min: float
    num_segments: int
    avg_congestion: float
    used_predictions: bool

def load_graph():
    """Load Bangalore road graph"""
    global G
    
    if not GRAPH_PATH.exists():
        raise FileNotFoundError(
            f"Graph file not found at {GRAPH_PATH}. "
            f"Please run: python routing/build_graph.py"
        )
    
    print(f"Loading graph from {GRAPH_PATH}...")
    G = ox.load_graphml(GRAPH_PATH)
    
    # Add base travel times if not present
    if 'travel_time' not in list(G.edges(data=True))[0][2]:
        print("Adding travel time attributes...")
        G = ox.add_edge_speeds(G)
        G = ox.add_edge_travel_times(G)
    
    print(f"✓ Loaded graph: {len(G.nodes)} nodes, {len(G.edges)} edges")
    
    return G

def connect_db():
    """Create database connection"""
    return psycopg2.connect(**DB_CONFIG)

def get_predictions_from_db() -> Dict[str, float]:
    """
    Fetch recent predictions from database
    Returns dict mapping segment_id -> predicted congestion
    """
    conn = connect_db()
    cursor = conn.cursor()
    
    # Get most recent predictions for each segment
    query = """
        SELECT DISTINCT ON (segment_id)
            segment_id,
            segment_name,
            predicted_congestion_30min
        FROM (
            SELECT 
                segment_id,
                segment_name,
                target_congestion_30min as predicted_congestion_30min,
                timestamp_utc
            FROM training_features
            WHERE target_congestion_30min IS NOT NULL
            ORDER BY timestamp_utc DESC
            LIMIT 100
        ) recent
        ORDER BY segment_id, timestamp_utc DESC
    """
    
    cursor.execute(query)
    results = cursor.fetchall()
    
    predictions = {}
    for segment_id, segment_name, pred_congestion in results:
        predictions[segment_id] = float(pred_congestion) if pred_congestion else 0.0
    
    cursor.close()
    conn.close()
    
    return predictions

def get_segment_name_to_osmid_mapping() -> Dict[str, List[int]]:
    """
    Map our segment names to OSM way IDs
    This is a simplified mapping - in production, use spatial joins
    """
    # Known segment coordinates (from producer)
    segment_coords = {
        "MG_Road": (12.9716, 77.5946),
        "Whitefield_Road": (12.9698, 77.7499),
        "Hebbal": (13.0358, 77.5970),
        "Marathahalli": (12.9591, 77.7011),
        "Airport_Road": (13.1986, 77.7066),
        "Silk_Board": (12.9176, 77.6227),
        "Indiranagar": (12.9784, 77.6408),
        "Koramangala": (12.9352, 77.6245),
        "Yeshwanthpur": (13.0280, 77.5420),
        "HSR_Layout": (12.9082, 77.6476)
    }
    
    mapping = {}
    
    if G is None:
        return mapping
    
    # Find nearest OSM edges for each segment
    for segment_name, (lat, lon) in segment_coords.items():
        try:
            # Get nearest node
            nearest_node = ox.distance.nearest_nodes(G, lon, lat)
            
            # Get edges connected to this node
            edges = list(G.edges(nearest_node, keys=True, data=True))
            
            # Collect OSM IDs
            osm_ids = []
            for u, v, k, data in edges[:5]:  # Take up to 5 nearest edges
                if 'osmid' in data:
                    osmid = data['osmid']
                    if isinstance(osmid, list):
                        osm_ids.extend(osmid)
                    else:
                        osm_ids.append(osmid)
            
            if osm_ids:
                mapping[segment_name] = osm_ids
                
        except Exception as e:
            print(f"Warning: Could not map {segment_name}: {e}")
            continue
    
    return mapping

def update_runtime_weights(predictions: Dict[str, float]):
    """
    Update graph edge weights based on predicted congestion
    
    Args:
        predictions: Dict mapping segment_id -> predicted congestion [0-1]
    """
    global G
    
    if not predictions:
        # Use base travel times - ensure all positive
        for u, v, k, data in G.edges(keys=True, data=True):
            base_time = data.get('travel_time', None)
            if base_time is None or base_time <= 0:
                length = data.get('length', 100)
                base_time = max(1.0, length / 10.0)
            data['runtime_weight'] = base_time
        return
    
    # Get mapping from our segments to OSM IDs
    segment_to_osm = get_segment_name_to_osmid_mapping()
    
    # Create OSM ID -> congestion mapping
    osm_congestion = {}
    for segment_id, pred_congestion in predictions.items():
        if segment_id in segment_to_osm:
            for osm_id in segment_to_osm[segment_id]:
                osm_congestion[osm_id] = pred_congestion
    
    # Update edge weights
    updated_count = 0
    for u, v, k, data in G.edges(keys=True, data=True):
        # Get base travel time - ensure positive value
        base_time = data.get('travel_time', None)
        if base_time is None or base_time <= 0:
            # Fallback: estimate from length (assume 10 m/s average speed)
            length = data.get('length', 100)
            base_time = max(1.0, length / 10.0)
        
        # Get OSM ID
        osmid = data.get('osmid')
        
        # Find congestion prediction
        pred_congestion = 0.0
        if osmid:
            if isinstance(osmid, list):
                # Take average if multiple IDs
                preds = [osm_congestion.get(oid, 0.0) for oid in osmid]
                pred_congestion = sum(preds) / len(preds) if preds else 0.0
            else:
                pred_congestion = osm_congestion.get(osmid, 0.0)
        
        # Apply congestion multiplier: base_time * (1 + 1.5 * congestion)
        # congestion=0 -> 1x, congestion=1 -> 2.5x travel time
        # Ensure weight is always positive
        weight = max(0.1, base_time * (1 + 1.5 * max(0, pred_congestion)))
        data['runtime_weight'] = weight
        
        if pred_congestion > 0:
            updated_count += 1
    
    print(f"  Updated {updated_count} edges with predictions")

def get_cached_predictions(force_refresh=False) -> Dict[str, float]:
    """Get predictions with caching"""
    global prediction_cache, cache_timestamp
    
    now = datetime.now()
    
    # Check cache validity
    if (not force_refresh and 
        cache_timestamp and 
        (now - cache_timestamp).total_seconds() < CACHE_TTL_SECONDS):
        return prediction_cache
    
    # Refresh cache
    print("Refreshing prediction cache...")
    prediction_cache = get_predictions_from_db()
    cache_timestamp = now
    print(f"  Cached {len(prediction_cache)} predictions")
    
    return prediction_cache

@app.on_event("startup")
async def startup_event():
    """Load graph on startup"""
    try:
        load_graph()
        # Preload predictions
        predictions = get_cached_predictions()
        if predictions:
            update_runtime_weights(predictions)
            print(f"✓ Initialized with {len(predictions)} predictions")
        else:
            print("⚠ No predictions available, using base travel times")
    except Exception as e:
        print(f"❌ Error loading graph: {e}")
        raise

@app.get("/")
def root():
    """Root endpoint"""
    return {
        "service": "ITMS Routing Service",
        "version": "1.0.0",
        "status": "running",
        "graph_loaded": G is not None,
        "cached_predictions": len(prediction_cache)
    }

@app.get("/health")
def health():
    """Health check"""
    return {
        "status": "healthy" if G is not None else "graph_not_loaded",
        "graph_nodes": len(G.nodes) if G else 0,
        "graph_edges": len(G.edges) if G else 0,
        "cached_predictions": len(prediction_cache),
        "cache_age_seconds": (datetime.now() - cache_timestamp).total_seconds() if cache_timestamp else None
    }

@app.post("/route", response_model=RouteResponse)
def get_route(request: RouteRequest):
    """
    Calculate shortest route considering traffic predictions
    
    Args:
        request: RouteRequest with source/destination coordinates
    
    Returns:
        RouteResponse with path and estimated time
    """
    if G is None:
        raise HTTPException(status_code=503, detail="Graph not loaded")
    
    try:
        # Update weights with latest predictions
        if request.use_predictions:
            predictions = get_cached_predictions()
            update_runtime_weights(predictions)
        else:
            # Use base weights
            update_runtime_weights({})
        
        # Find nearest nodes
        src_node = ox.distance.nearest_nodes(G, request.src_lon, request.src_lat)
        dst_node = ox.distance.nearest_nodes(G, request.dst_lon, request.dst_lat)
        
        # Calculate shortest path
        path = nx.shortest_path(
            G, 
            src_node, 
            dst_node, 
            weight='runtime_weight'
        )
        
        # Extract path details
        path_coords = [(G.nodes[node]['y'], G.nodes[node]['x']) for node in path]
        
        # Calculate total distance and time
        total_distance = 0
        total_time = 0
        total_congestion = 0
        
        for i in range(len(path) - 1):
            u, v = path[i], path[i+1]
            # Handle multi-edge graph
            edge_data = G.get_edge_data(u, v)
            if edge_data:
                # Get first edge if multiple
                edge = list(edge_data.values())[0]
                total_distance += edge.get('length', 0)
                total_time += edge.get('runtime_weight', 0)
                
                # Estimate congestion from weight
                base_time = edge.get('travel_time', edge.get('length', 0) / 10)
                if base_time > 0:
                    congestion = (edge.get('runtime_weight', base_time) / base_time - 1) / 1.5
                    total_congestion += max(0, min(1, congestion))
        
        avg_congestion = total_congestion / (len(path) - 1) if len(path) > 1 else 0
        
        return RouteResponse(
            path_nodes=path,
            path_coords=path_coords,
            total_distance_m=total_distance,
            estimated_time_sec=total_time,
            estimated_time_min=total_time / 60,
            num_segments=len(path) - 1,
            avg_congestion=avg_congestion,
            used_predictions=request.use_predictions
        )
        
    except nx.NetworkXNoPath:
        raise HTTPException(
            status_code=404, 
            detail="No path found between source and destination"
        )
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Routing error: {str(e)}")

@app.get("/route")
def get_route_params(
    src_lat: float = Query(..., description="Source latitude"),
    src_lon: float = Query(..., description="Source longitude"),
    dst_lat: float = Query(..., description="Destination latitude"),
    dst_lon: float = Query(..., description="Destination longitude"),
    use_predictions: bool = Query(True, description="Use traffic predictions")
):
    """GET endpoint for routing (for easy browser testing)"""
    request = RouteRequest(
        src_lat=src_lat,
        src_lon=src_lon,
        dst_lat=dst_lat,
        dst_lon=dst_lon,
        use_predictions=use_predictions
    )
    return get_route(request)

@app.post("/refresh-predictions")
def refresh_predictions():
    """Force refresh prediction cache"""
    predictions = get_cached_predictions(force_refresh=True)
    update_runtime_weights(predictions)
    
    return {
        "status": "refreshed",
        "predictions_count": len(predictions),
        "timestamp": cache_timestamp.isoformat() if cache_timestamp else None
    }

@app.get("/predictions")
def get_predictions_endpoint():
    """Get current cached predictions"""
    return {
        "predictions": prediction_cache,
        "count": len(prediction_cache),
        "cache_age_seconds": (datetime.now() - cache_timestamp).total_seconds() if cache_timestamp else None
    }

@app.get("/segments")
def get_segments():
    """Get monitored segments with their coordinates"""
    segments = {
        "MG_Road": {"lat": 12.9716, "lon": 77.5946},
        "Whitefield_Road": {"lat": 12.9698, "lon": 77.7499},
        "Hebbal": {"lat": 13.0358, "lon": 77.5970},
        "Marathahalli": {"lat": 12.9591, "lon": 77.7011},
        "Airport_Road": {"lat": 13.1986, "lon": 77.7066},
        "Silk_Board": {"lat": 12.9176, "lon": 77.6227},
        "Indiranagar": {"lat": 12.9784, "lon": 77.6408},
        "Koramangala": {"lat": 12.9352, "lon": 77.6245},
        "Yeshwanthpur": {"lat": 13.0280, "lon": 77.5420},
        "HSR_Layout": {"lat": 12.9082, "lon": 77.6476}
    }
    return segments

def main():
    """Run routing server"""
    import uvicorn
    
    print("=" * 60)
    print("ITMS Routing Service")
    print("=" * 60)
    
    uvicorn.run(
        app, 
        host="0.0.0.0", 
        port=8001,
        log_level="info"
    )

if __name__ == "__main__":
    main()
