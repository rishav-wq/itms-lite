"""
Random Forest Model Training for Traffic Congestion Prediction
Predicts congestion 30 minutes ahead using engineered features
"""
import pandas as pd
import numpy as np
from sklearn.ensemble import RandomForestRegressor
from sklearn.model_selection import train_test_split
from sklearn.metrics import mean_squared_error, mean_absolute_error, r2_score
import joblib
import os
from pathlib import Path
from datetime import datetime
import psycopg2
from dotenv import load_dotenv
import json

# Load environment variables
load_dotenv(Path(__file__).parent.parent / ".env.example")

DB_CONFIG = {
    "host": os.getenv("DB_HOST", "localhost"),
    "port": int(os.getenv("DB_PORT", 5432)),
    "database": os.getenv("DB_NAME", "itms_db"),
    "user": os.getenv("DB_USER", "postgres"),
    "password": os.getenv("DB_PASSWORD", "postgres")
}

MODEL_DIR = Path(__file__).parent / "models"
MODEL_DIR.mkdir(exist_ok=True)

# Feature columns to use for training
FEATURE_COLUMNS = [
    'current_speed',
    'current_congestion',
    'free_flow_speed',
    'lag_1min_speed',
    'lag_5min_speed',
    'lag_10min_speed',
    'lag_15min_speed',
    'lag_1min_congestion',
    'lag_5min_congestion',
    'rolling_mean_5min_speed',
    'rolling_mean_15min_speed',
    'rolling_std_5min_speed',
    'rolling_std_15min_speed',
    'speed_change_rate',
    'hour_of_day',
    'day_of_week',
    'is_weekend',
    'is_rush_hour',
    'minute_of_hour',
    'neighbor_mean_speed',
    'neighbor_mean_congestion'
]

# Target column - note: ml_ready_features view renames this to 'target'
TARGET_COLUMN = 'target'

def connect_db():
    """Create database connection"""
    return psycopg2.connect(**DB_CONFIG)

def load_training_data(min_samples=50):
    """
    Load ML-ready features from database
    
    Args:
        min_samples: Minimum number of complete samples required
    
    Returns:
        pandas DataFrame with features and target
    """
    print("Loading training data from database...")
    
    conn = connect_db()
    
    # Query to get complete training samples
    query = """
        SELECT * FROM ml_ready_features
        ORDER BY timestamp_utc
    """
    
    df = pd.read_sql_query(query, conn)
    conn.close()
    
    if len(df) < min_samples:
        raise ValueError(
            f"Insufficient training data: {len(df)} samples (need {min_samples}). "
            "Wait for more data to accumulate or run feature builder."
        )
    
    print(f"✓ Loaded {len(df)} training samples")
    print(f"  Time range: {df['timestamp_utc'].min()} to {df['timestamp_utc'].max()}")
    print(f"  Segments: {df['segment_id'].nunique()}")
    
    return df

def prepare_features(df):
    """
    Prepare features for training
    
    Args:
        df: DataFrame with raw features
    
    Returns:
        X (features), y (target), feature_names
    """
    print("\nPreparing features...")
    
    # Select feature columns
    X = df[FEATURE_COLUMNS].copy()
    y = df[TARGET_COLUMN].copy()
    
    # Handle missing values (fill with median)
    print(f"  Missing values before imputation:")
    missing = X.isnull().sum()
    if missing.sum() > 0:
        for col in missing[missing > 0].index:
            print(f"    {col}: {missing[col]} ({missing[col]/len(X)*100:.1f}%)")
        
        # Fill missing values with column median
        X = X.fillna(X.median())
        print(f"  ✓ Filled missing values with median")
    
    # Convert boolean to int
    X['is_weekend'] = X['is_weekend'].astype(int)
    X['is_rush_hour'] = X['is_rush_hour'].astype(int)
    
    print(f"✓ Feature matrix shape: {X.shape}")
    print(f"✓ Target distribution:")
    print(f"    Min: {y.min():.3f}")
    print(f"    Mean: {y.mean():.3f}")
    print(f"    Max: {y.max():.3f}")
    
    return X, y, X.columns.tolist()

def time_based_split(df, X, y, test_size=0.2):
    """
    Split data by time (important for time series!)
    Most recent data becomes test set
    
    Args:
        df: Original DataFrame with timestamp
        X: Features
        y: Target
        test_size: Fraction for test set
    
    Returns:
        X_train, X_test, y_train, y_test
    """
    print(f"\nSplitting data (time-based split, {test_size*100:.0f}% test)...")
    
    # Sort by time and split
    split_idx = int(len(df) * (1 - test_size))
    
    X_train = X.iloc[:split_idx]
    X_test = X.iloc[split_idx:]
    y_train = y.iloc[:split_idx]
    y_test = y.iloc[split_idx:]
    
    train_time_range = (df['timestamp_utc'].iloc[0], df['timestamp_utc'].iloc[split_idx-1])
    test_time_range = (df['timestamp_utc'].iloc[split_idx], df['timestamp_utc'].iloc[-1])
    
    print(f"✓ Training set: {len(X_train)} samples")
    print(f"    Time: {train_time_range[0]} to {train_time_range[1]}")
    print(f"✓ Test set: {len(X_test)} samples")
    print(f"    Time: {test_time_range[0]} to {test_time_range[1]}")
    
    return X_train, X_test, y_train, y_test

def train_random_forest(X_train, y_train, n_estimators=100, max_depth=20, random_state=42):
    """
    Train Random Forest model
    
    Args:
        X_train: Training features
        y_train: Training target
        n_estimators: Number of trees
        max_depth: Maximum tree depth
        random_state: Random seed
    
    Returns:
        Trained model
    """
    print(f"\nTraining Random Forest model...")
    print(f"  Parameters:")
    print(f"    n_estimators: {n_estimators}")
    print(f"    max_depth: {max_depth}")
    print(f"    random_state: {random_state}")
    
    model = RandomForestRegressor(
        n_estimators=n_estimators,
        max_depth=max_depth,
        random_state=random_state,
        n_jobs=-1,  # Use all CPU cores
        verbose=0
    )
    
    model.fit(X_train, y_train)
    
    print(f"✓ Model trained successfully")
    
    return model

def evaluate_model(model, X_train, y_train, X_test, y_test, feature_names):
    """
    Evaluate model performance
    
    Args:
        model: Trained model
        X_train, y_train: Training data
        X_test, y_test: Test data
        feature_names: List of feature names
    
    Returns:
        dict with evaluation metrics
    """
    print("\n" + "=" * 60)
    print("Model Evaluation")
    print("=" * 60)
    
    # Predictions
    y_train_pred = model.predict(X_train)
    y_test_pred = model.predict(X_test)
    
    # Metrics
    train_rmse = np.sqrt(mean_squared_error(y_train, y_train_pred))
    test_rmse = np.sqrt(mean_squared_error(y_test, y_test_pred))
    
    train_mae = mean_absolute_error(y_train, y_train_pred)
    test_mae = mean_absolute_error(y_test, y_test_pred)
    
    train_r2 = r2_score(y_train, y_train_pred)
    test_r2 = r2_score(y_test, y_test_pred)
    
    print("\n📊 Performance Metrics:")
    print(f"\nTraining Set:")
    print(f"  RMSE: {train_rmse:.4f}")
    print(f"  MAE:  {train_mae:.4f}")
    print(f"  R²:   {train_r2:.4f}")
    
    print(f"\nTest Set:")
    print(f"  RMSE: {test_rmse:.4f}  {'✓ Good' if test_rmse < 0.15 else '⚠ Could be better'}")
    print(f"  MAE:  {test_mae:.4f}  {'✓ Good' if test_mae < 0.10 else '⚠ Could be better'}")
    print(f"  R²:   {test_r2:.4f}  {'✓ Good' if test_r2 > 0.7 else '⚠ Could be better'}")
    
    # Feature importance
    print(f"\n🔍 Top 10 Most Important Features:")
    feature_importance = pd.DataFrame({
        'feature': feature_names,
        'importance': model.feature_importances_
    }).sort_values('importance', ascending=False)
    
    for idx, row in feature_importance.head(10).iterrows():
        print(f"  {row['feature']:30s}: {row['importance']:.4f}")
    
    # Sample predictions
    print(f"\n📈 Sample Predictions (first 10 test samples):")
    print(f"{'Actual':>10} {'Predicted':>10} {'Error':>10}")
    print("-" * 35)
    for i in range(min(10, len(y_test))):
        actual = y_test.iloc[i]
        predicted = y_test_pred[i]
        error = abs(actual - predicted)
        print(f"{actual:10.4f} {predicted:10.4f} {error:10.4f}")
    
    metrics = {
        'train_rmse': train_rmse,
        'test_rmse': test_rmse,
        'train_mae': train_mae,
        'test_mae': test_mae,
        'train_r2': train_r2,
        'test_r2': test_r2,
        'feature_importance': feature_importance.to_dict('records'),
        'train_samples': len(X_train),
        'test_samples': len(X_test),
        'trained_at': datetime.now().isoformat()
    }
    
    return metrics

def save_model(model, metrics, feature_names, model_name="rf_30min"):
    """
    Save trained model and metadata
    
    Args:
        model: Trained model
        metrics: Evaluation metrics
        feature_names: List of feature names
        model_name: Model filename prefix
    """
    print(f"\n💾 Saving model...")
    
    # Save model
    model_path = MODEL_DIR / f"{model_name}.pkl"
    joblib.dump(model, model_path)
    print(f"✓ Model saved: {model_path}")
    
    # Save metadata
    metadata = {
        'model_name': model_name,
        'model_type': 'RandomForestRegressor',
        'feature_names': feature_names,
        'target_variable': TARGET_COLUMN,
        'metrics': metrics,
        'model_params': {
            'n_estimators': model.n_estimators,
            'max_depth': model.max_depth
        }
    }
    
    metadata_path = MODEL_DIR / f"{model_name}_metadata.json"
    with open(metadata_path, 'w') as f:
        json.dump(metadata, f, indent=2)
    print(f"✓ Metadata saved: {metadata_path}")
    
    return model_path, metadata_path

def load_model(model_name="rf_30min"):
    """
    Load trained model and metadata
    
    Args:
        model_name: Model filename prefix
    
    Returns:
        model, metadata dict
    """
    model_path = MODEL_DIR / f"{model_name}.pkl"
    metadata_path = MODEL_DIR / f"{model_name}_metadata.json"
    
    if not model_path.exists():
        raise FileNotFoundError(f"Model not found: {model_path}")
    
    model = joblib.load(model_path)
    
    with open(metadata_path, 'r') as f:
        metadata = json.load(f)
    
    return model, metadata

def main():
    """Main training pipeline"""
    print("=" * 60)
    print("Traffic Congestion Prediction - Model Training")
    print("=" * 60)
    
    try:
        # Load data
        df = load_training_data(min_samples=20)  # Lower threshold for demo
        
        # Prepare features
        X, y, feature_names = prepare_features(df)
        
        # Split data (time-based)
        X_train, X_test, y_train, y_test = time_based_split(df, X, y, test_size=0.2)
        
        # Train model
        model = train_random_forest(X_train, y_train, n_estimators=100, max_depth=20)
        
        # Evaluate
        metrics = evaluate_model(model, X_train, y_train, X_test, y_test, feature_names)
        
        # Save model
        model_path, metadata_path = save_model(model, metrics, feature_names)
        
        print("\n" + "=" * 60)
        print("✓ Training Complete!")
        print("=" * 60)
        print(f"\nModel ready for predictions:")
        print(f"  Model file: {model_path}")
        print(f"  Test RMSE: {metrics['test_rmse']:.4f}")
        print(f"  Test R²: {metrics['test_r2']:.4f}")
        
    except ValueError as e:
        print(f"\n❌ Error: {e}")
        print("\n💡 Next steps:")
        print("  1. Let data collection run for 30+ minutes")
        print("  2. Run feature builder: python processing/feature_builder.py")
        print("  3. Try training again")
    except Exception as e:
        print(f"\n❌ Unexpected error: {e}")
        import traceback
        traceback.print_exc()

if __name__ == "__main__":
    main()
