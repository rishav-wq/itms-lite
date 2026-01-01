"""
FastAPI Model Server for Traffic Congestion Predictions
Serves real-time predictions via REST API
"""
from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel, Field
from typing import List, Optional, Dict
import pandas as pd
import numpy as np
from datetime import datetime
import sys
from pathlib import Path
import psycopg2
from dotenv import load_dotenv
import os

# Add parent directory to path for imports
sys.path.append(str(Path(__file__).parent.parent))
from ml.train_rf import load_model, FEATURE_COLUMNS, connect_db

# Load environment
load_dotenv(Path(__file__).parent.parent / ".env.example")

def get_congestion_level(congestion_score: float) -> str:
    """Convert congestion score to level label"""
    if congestion_score < 0.25:
        return "Low"
    elif congestion_score < 0.50:
        return "Medium"
    elif congestion_score < 0.75:
        return "High"
    else:
        return "Critical"

# Initialize FastAPI
app = FastAPI(
    title="ITMS Traffic Prediction API",
    description="Real-time traffic congestion prediction service",
    version="1.0.0"
)

# Enable CORS (allow requests from web browsers)
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Global model variable
MODEL = None
MODEL_METADATA = None

# Pydantic models for request/response validation
class PredictionFeatures(BaseModel):
    """Features required for prediction"""
    current_speed: float = Field(..., ge=0, le=200, description="Current speed in km/h")
    current_congestion: float = Field(..., ge=0, le=1, description="Current congestion score")
    free_flow_speed: float = Field(..., ge=0, le=200, description="Free flow speed in km/h")
    lag_1min_speed: Optional[float] = Field(None, description="Speed 1 minute ago")
    lag_5min_speed: Optional[float] = Field(None, description="Speed 5 minutes ago")
    lag_10min_speed: Optional[float] = Field(None, description="Speed 10 minutes ago")
    lag_15min_speed: Optional[float] = Field(None, description="Speed 15 minutes ago")
    lag_1min_congestion: Optional[float] = Field(None, description="Congestion 1 minute ago")
    lag_5min_congestion: Optional[float] = Field(None, description="Congestion 5 minutes ago")
    rolling_mean_5min_speed: Optional[float] = Field(None, description="5-min rolling mean speed")
    rolling_mean_15min_speed: Optional[float] = Field(None, description="15-min rolling mean speed")
    rolling_std_5min_speed: Optional[float] = Field(None, description="5-min rolling std")
    rolling_std_15min_speed: Optional[float] = Field(None, description="15-min rolling std")
    speed_change_rate: Optional[float] = Field(None, description="Speed change rate")
    hour_of_day: int = Field(..., ge=0, le=23, description="Hour of day (0-23)")
    day_of_week: int = Field(..., ge=0, le=6, description="Day of week (0=Mon, 6=Sun)")
    is_weekend: bool = Field(..., description="Is weekend")
    is_rush_hour: bool = Field(..., description="Is rush hour")
    minute_of_hour: int = Field(..., ge=0, le=59, description="Minute of hour")
    neighbor_mean_speed: Optional[float] = Field(None, description="Mean speed of neighboring segments")
    neighbor_mean_congestion: Optional[float] = Field(None, description="Mean congestion of neighbors")

class SinglePredictionRequest(BaseModel):
    """Request for single segment prediction"""
    segment_id: str = Field(..., description="Segment identifier")
    features: PredictionFeatures

class BatchPredictionRequest(BaseModel):
    """Request for batch prediction"""
    rows: List[Dict] = Field(..., description="List of feature dictionaries")

class PredictionResponse(BaseModel):
    """Response with prediction"""
    segment_id: Optional[str] = None
    predicted_congestion: float = Field(..., description="Predicted congestion (0-1)")
    congestion_level: str = Field(..., description="Low, Medium, or High")
    confidence: float = Field(..., description="Model confidence")
    timestamp: str = Field(..., description="Prediction timestamp")

class BatchPredictionResponse(BaseModel):
    """Response for batch prediction"""
    predictions: List[float] = Field(..., description="List of predictions")
    count: int = Field(..., description="Number of predictions")

class HealthResponse(BaseModel):
    """Health check response"""
    status: str
    model_loaded: bool
    model_version: Optional[str] = None
    model_metrics: Optional[Dict] = None

class SegmentStatus(BaseModel):
    """Current status of a segment"""
    segment_id: str
    segment_name: str
    current_speed: float
    current_congestion: float
    predicted_congestion: float
    congestion_level: str  # Low, Medium, High, Critical
    timestamp: str
    lat: float
    lon: float

@app.on_event("startup")
async def load_ml_model():
    """Load the trained model on startup"""
    global MODEL, MODEL_METADATA
    
    try:
        MODEL, MODEL_METADATA = load_model("rf_30min")
        print(f"✓ Model loaded successfully")
        print(f"  Test RMSE: {MODEL_METADATA['metrics']['test_rmse']:.4f}")
        print(f"  Test R²: {MODEL_METADATA['metrics']['test_r2']:.4f}")
    except FileNotFoundError:
        print("⚠️  Model not found. Train a model first: python ml/train_rf.py")
        MODEL = None
        MODEL_METADATA = None
    except Exception as e:
        print(f"❌ Error loading model: {e}")
        MODEL = None
        MODEL_METADATA = None

@app.get("/", response_model=Dict)
async def root():
    """Root endpoint - API information"""
    return {
        "name": "ITMS Traffic Prediction API",
        "version": "1.0.0",
        "description": "Real-time traffic congestion prediction service",
        "endpoints": {
            "/health": "Health check",
            "/predict": "Single prediction (POST)",
            "/predict/batch": "Batch predictions (POST)",
            "/segments": "Get all segments with predictions",
            "/segment/{segment_id}": "Get specific segment prediction",
            "/docs": "Interactive API documentation"
        }
    }

@app.get("/health", response_model=HealthResponse)
async def health_check():
    """Health check endpoint"""
    if MODEL is None:
        return HealthResponse(
            status="unhealthy",
            model_loaded=False,
            model_version=None,
            model_metrics=None
        )
    
    return HealthResponse(
        status="healthy",
        model_loaded=True,
        model_version=MODEL_METADATA.get('trained_at', 'unknown'),
        model_metrics={
            'test_rmse': MODEL_METADATA['metrics']['test_rmse'],
            'test_r2': MODEL_METADATA['metrics']['test_r2']
        }
    )

@app.post("/predict", response_model=PredictionResponse)
async def predict_single(request: SinglePredictionRequest):
    """
    Predict congestion for a single segment
    
    Returns predicted congestion 30 minutes ahead
    """
    if MODEL is None:
        raise HTTPException(status_code=503, detail="Model not loaded")
    
    # Convert features to DataFrame
    features_dict = request.features.dict()
    df = pd.DataFrame([features_dict])
    
    # Ensure correct column order
    df = df[FEATURE_COLUMNS]
    
    # Fill missing values with median (from training)
    df = df.fillna(df.median())
    
    # Convert boolean to int
    df['is_weekend'] = df['is_weekend'].astype(int)
    df['is_rush_hour'] = df['is_rush_hour'].astype(int)
    
    # Predict
    prediction = MODEL.predict(df)[0]
    
    # Determine congestion level
    if prediction < 0.3:
        level = "Low"
    elif prediction < 0.6:
        level = "Medium"
    else:
        level = "High"
    
    # Estimate confidence (based on R² score)
    confidence = MODEL_METADATA['metrics']['test_r2']
    
    return PredictionResponse(
        segment_id=request.segment_id,
        predicted_congestion=float(prediction),
        congestion_level=level,
        confidence=float(confidence),
        timestamp=datetime.now().isoformat()
    )

@app.post("/predict/batch", response_model=BatchPredictionResponse)
async def predict_batch(request: BatchPredictionRequest):
    """
    Predict congestion for multiple segments
    
    Accepts array of feature dictionaries
    """
    if MODEL is None:
        raise HTTPException(status_code=503, detail="Model not loaded")
    
    if not request.rows:
        raise HTTPException(status_code=400, detail="No data provided")
    
    # Convert to DataFrame
    df = pd.DataFrame(request.rows)
    
    # Ensure correct columns
    df = df[FEATURE_COLUMNS]
    
    # Fill missing values
    df = df.fillna(df.median())
    
    # Convert boolean to int
    df['is_weekend'] = df['is_weekend'].astype(int)
    df['is_rush_hour'] = df['is_rush_hour'].astype(int)
    
    # Predict
    predictions = MODEL.predict(df)
    
    return BatchPredictionResponse(
        predictions=predictions.tolist(),
        count=len(predictions)
    )

@app.get("/segments", response_model=List[SegmentStatus])
async def get_all_segments():
    """
    Get current status and predictions for all segments
    
    Fetches latest data from database and makes predictions if model available
    """
    try:
        conn = connect_db()
        
        if MODEL is None:
            # No model - return current status only
            query = """
                SELECT DISTINCT ON (segment_id)
                    segment_id,
                    segment_name,
                    timestamp_utc,
                    speed_kmph as current_speed,
                    congestion_score as current_congestion,
                    free_flow_kmph as free_flow_speed,
                    lat,
                    lon
                FROM processed_traffic_samples
                ORDER BY segment_id, timestamp_utc DESC
            """
            
            df = pd.read_sql_query(query, conn)
            conn.close()
            
            segments = []
            for _, row in df.iterrows():
                # Calculate congestion based on speed ratio
                speed_ratio = row['current_speed'] / row['free_flow_speed'] if row['free_flow_speed'] > 0 else 1.0
                
                if speed_ratio >= 0.75:
                    level = "Low"
                elif speed_ratio >= 0.5:
                    level = "Medium"
                elif speed_ratio >= 0.25:
                    level = "High"
                else:
                    level = "Critical"
                
                segments.append(SegmentStatus(
                    segment_id=row['segment_id'],
                    segment_name=row['segment_name'],
                    timestamp=row['timestamp_utc'].isoformat(),
                    current_speed=float(row['current_speed']),
                    current_congestion=float(row['current_congestion']),
                    predicted_speed=float(row['current_speed']),  # No prediction
                    predicted_congestion=float(row['current_congestion']),  # No prediction
                    congestion_level=level,
                    lat=float(row['lat']),
                    lon=float(row['lon'])
                ))
            
            return segments
        
        # Model is loaded - continue with predictions
        
        # Query latest features for each segment
        query = """
            WITH latest AS (
                SELECT DISTINCT ON (segment_id)
                    segment_id,
                    segment_name,
                    timestamp_utc,
                    current_speed,
                    current_congestion,
                    lag_1min_speed,
                    lag_5min_speed,
                    lag_10min_speed,
                    lag_15min_speed,
                    lag_1min_congestion,
                    lag_5min_congestion,
                    rolling_mean_5min_speed,
                    rolling_mean_15min_speed,
                    rolling_std_5min_speed,
                    rolling_std_15min_speed,
                    speed_change_rate,
                    hour_of_day,
                    day_of_week,
                    is_weekend,
                    is_rush_hour,
                    minute_of_hour,
                    neighbor_mean_speed,
                    neighbor_mean_congestion,
                    free_flow_speed,
                    lat,
                    lon
                FROM training_features
                ORDER BY segment_id, timestamp_utc DESC
            )
            SELECT * FROM latest;
        """
        
        df = pd.read_sql_query(query, conn)
        conn.close()
        
        if len(df) == 0:
            return []
        
        # Prepare features for prediction
        features_df = df[FEATURE_COLUMNS].copy()
        features_df = features_df.fillna(features_df.median())
        features_df['is_weekend'] = features_df['is_weekend'].astype(int)
        features_df['is_rush_hour'] = features_df['is_rush_hour'].astype(int)
        
        # Predict
        predictions = MODEL.predict(features_df)
        
        # Build response
        results = []
        for idx, row in df.iterrows():
            pred = predictions[idx]
            
            if pred < 0.3:
                level = "Low"
            elif pred < 0.6:
                level = "Medium"
            else:
                level = "High"
            
            if pred < 0.25:
                level = "Low"
            elif pred < 0.5:
                level = "Medium"
            elif pred < 0.75:
                level = "High"
            else:
                level = "Critical"
            
            results.append(SegmentStatus(
                segment_id=row['segment_id'],
                segment_name=row['segment_name'],
                current_speed=float(row['current_speed']),
                current_congestion=float(row['current_congestion']),
                predicted_congestion=float(pred),
                congestion_level=level,
                timestamp=str(row['timestamp_utc']),
                lat=float(row['lat']),
                lon=float(row['lon'])
            ))
        
        return results
    
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Database error: {str(e)}")

@app.get("/segment/{segment_id}", response_model=SegmentStatus)
async def get_segment(segment_id: str):
    """Get current status and prediction for specific segment"""
    segments = await get_all_segments()
    
    for segment in segments:
        if segment.segment_id == segment_id:
            return segment
    
    raise HTTPException(status_code=404, detail=f"Segment {segment_id} not found")

if __name__ == "__main__":
    import uvicorn
    
    port = int(os.getenv("API_PORT", 8000))
    host = os.getenv("API_HOST", "0.0.0.0")
    
    print(f"Starting ITMS Model Server on {host}:{port}")
    uvicorn.run(app, host=host, port=port, reload=False)
