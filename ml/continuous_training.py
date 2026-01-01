"""
Continuous Model Training Pipeline
Automatically retrains model as new data arrives
"""
import time
from datetime import datetime, timedelta
from pathlib import Path
import psycopg2
from dotenv import load_dotenv
import os

# Import training functions
from train_rf import (
    load_training_data, prepare_features, time_based_split,
    train_random_forest, evaluate_model, save_model, load_model,
    connect_db, MODEL_DIR
)

load_dotenv(Path(__file__).parent.parent / ".env.example")

# Configuration
MIN_SAMPLES_FOR_INITIAL_TRAINING = 50
MIN_NEW_SAMPLES_FOR_RETRAIN = 20  # Retrain when we have 20+ new samples
RETRAIN_CHECK_INTERVAL = 300  # Check every 5 minutes
MIN_IMPROVEMENT_THRESHOLD = 0.02  # Model must improve by 2% to replace

def get_sample_count(conn):
    """Get count of training samples"""
    cursor = conn.cursor()
    cursor.execute("SELECT COUNT(*) FROM ml_ready_features")
    count = cursor.fetchone()[0]
    cursor.close()
    return count

def get_last_training_time():
    """Get timestamp of last model training"""
    metadata_path = MODEL_DIR / "rf_30min_metadata.json"
    if not metadata_path.exists():
        return None
    
    import json
    with open(metadata_path, 'r') as f:
        metadata = json.load(f)
    
    return datetime.fromisoformat(metadata['metrics']['trained_at'])

def should_retrain(conn, last_trained_samples=None):
    """
    Determine if model should be retrained
    
    Args:
        conn: Database connection
        last_trained_samples: Number of samples in last training
    
    Returns:
        (should_retrain, reason)
    """
    current_samples = get_sample_count(conn)
    
    # Check if model exists
    model_path = MODEL_DIR / "rf_30min.pkl"
    if not model_path.exists():
        if current_samples >= MIN_SAMPLES_FOR_INITIAL_TRAINING:
            return True, f"Initial training ({current_samples} samples available)"
        else:
            return False, f"Insufficient data ({current_samples}/{MIN_SAMPLES_FOR_INITIAL_TRAINING})"
    
    # Check if enough new data has accumulated
    if last_trained_samples is None:
        try:
            model, metadata = load_model("rf_30min")
            last_trained_samples = metadata['metrics']['train_samples'] + metadata['metrics']['test_samples']
        except:
            last_trained_samples = 0
    
    new_samples = current_samples - last_trained_samples
    
    if new_samples >= MIN_NEW_SAMPLES_FOR_RETRAIN:
        return True, f"New data accumulated ({new_samples} new samples, total {current_samples})"
    
    return False, f"Not enough new data ({new_samples}/{MIN_NEW_SAMPLES_FOR_RETRAIN})"

def train_and_evaluate():
    """
    Train new model and return performance metrics
    
    Returns:
        (model, metrics, feature_names) or (None, None, None) if failed
    """
    try:
        print("\n" + "=" * 60)
        print(f"Training New Model - {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}")
        print("=" * 60)
        
        # Load data
        df = load_training_data(min_samples=MIN_SAMPLES_FOR_INITIAL_TRAINING)
        
        # Prepare features
        X, y, feature_names = prepare_features(df)
        
        # Split data
        X_train, X_test, y_train, y_test = time_based_split(df, X, y, test_size=0.2)
        
        # Train
        model = train_random_forest(X_train, y_train, n_estimators=100, max_depth=20)
        
        # Evaluate
        metrics = evaluate_model(model, X_train, y_train, X_test, y_test, feature_names)
        
        return model, metrics, feature_names
    
    except Exception as e:
        print(f"❌ Training failed: {e}")
        return None, None, None

def compare_models(new_metrics, old_metrics):
    """
    Compare new model with old model
    
    Args:
        new_metrics: Metrics from new model
        old_metrics: Metrics from existing model
    
    Returns:
        (is_better, improvement_pct, reason)
    """
    # Primary metric: test RMSE (lower is better)
    old_rmse = old_metrics['test_rmse']
    new_rmse = new_metrics['test_rmse']
    
    improvement = (old_rmse - new_rmse) / old_rmse
    
    if improvement >= MIN_IMPROVEMENT_THRESHOLD:
        return True, improvement * 100, f"RMSE improved by {improvement*100:.1f}%"
    elif improvement > 0:
        return False, improvement * 100, f"Slight improvement ({improvement*100:.1f}%), but below threshold"
    else:
        return False, improvement * 100, f"Performance degraded ({improvement*100:.1f}%)"

def continuous_training_loop(check_interval=RETRAIN_CHECK_INTERVAL):
    """
    Main loop for continuous model training
    
    Args:
        check_interval: Seconds between retrain checks
    """
    print("=" * 60)
    print("Continuous Model Training Pipeline")
    print("=" * 60)
    print(f"Configuration:")
    print(f"  Minimum samples for initial training: {MIN_SAMPLES_FOR_INITIAL_TRAINING}")
    print(f"  Minimum new samples for retraining: {MIN_NEW_SAMPLES_FOR_RETRAIN}")
    print(f"  Check interval: {check_interval}s")
    print(f"  Improvement threshold: {MIN_IMPROVEMENT_THRESHOLD*100:.0f}%")
    print("\nStarting monitoring loop...")
    print("Press Ctrl+C to stop\n")
    
    last_trained_samples = None
    iteration = 0
    
    try:
        while True:
            iteration += 1
            timestamp = datetime.now().strftime('%Y-%m-%d %H:%M:%S')
            print(f"\n[Iteration {iteration}] {timestamp}")
            print("-" * 60)
            
            conn = connect_db()
            
            # Check if retraining is needed
            should_train, reason = should_retrain(conn, last_trained_samples)
            print(f"Status: {reason}")
            
            if should_train:
                print("\n🔄 Retraining triggered!")
                
                # Load old model metrics if exists
                old_metrics = None
                model_exists = (MODEL_DIR / "rf_30min.pkl").exists()
                if model_exists:
                    try:
                        _, old_metadata = load_model("rf_30min")
                        old_metrics = old_metadata['metrics']
                        print(f"\nCurrent model performance:")
                        print(f"  Test RMSE: {old_metrics['test_rmse']:.4f}")
                        print(f"  Test R²: {old_metrics['test_r2']:.4f}")
                    except:
                        pass
                
                # Train new model
                new_model, new_metrics, feature_names = train_and_evaluate()
                
                if new_model is not None:
                    # Decide whether to replace
                    if old_metrics is None:
                        # First model, always save
                        print("\n✅ Saving initial model...")
                        save_model(new_model, new_metrics, feature_names)
                        last_trained_samples = new_metrics['train_samples'] + new_metrics['test_samples']
                        print(f"✓ Initial model saved successfully!")
                    
                    else:
                        # Compare with existing model
                        is_better, improvement_pct, comparison_reason = compare_models(new_metrics, old_metrics)
                        
                        print(f"\n📊 Model Comparison:")
                        print(f"  Old RMSE: {old_metrics['test_rmse']:.4f}")
                        print(f"  New RMSE: {new_metrics['test_rmse']:.4f}")
                        print(f"  Result: {comparison_reason}")
                        
                        if is_better:
                            print(f"\n✅ New model is better! Replacing...")
                            save_model(new_model, new_metrics, feature_names)
                            last_trained_samples = new_metrics['train_samples'] + new_metrics['test_samples']
                            print(f"✓ Model updated successfully!")
                        else:
                            print(f"\n⚠️  Keeping existing model (new model not significantly better)")
                            last_trained_samples = new_metrics['train_samples'] + new_metrics['test_samples']
                else:
                    print("❌ Training failed, keeping existing model")
            
            conn.close()
            
            # Wait for next check
            print(f"\nNext check in {check_interval}s...")
            time.sleep(check_interval)
    
    except KeyboardInterrupt:
        print("\n\nContinuous training stopped by user")
    except Exception as e:
        print(f"\n❌ Unexpected error: {e}")
        import traceback
        traceback.print_exc()

def main():
    """Entry point"""
    import argparse
    
    parser = argparse.ArgumentParser(description="Continuous model training pipeline")
    parser.add_argument("--continuous", action="store_true", help="Run continuously")
    parser.add_argument("--once", action="store_true", help="Check once and exit")
    parser.add_argument("--interval", type=int, default=RETRAIN_CHECK_INTERVAL,
                      help="Seconds between retrain checks (default: 300)")
    parser.add_argument("--min-samples", type=int, default=MIN_SAMPLES_FOR_INITIAL_TRAINING,
                      help="Minimum samples for initial training (default: 50)")
    
    args = parser.parse_args()
    
    # Update globals if provided
    global MIN_SAMPLES_FOR_INITIAL_TRAINING
    MIN_SAMPLES_FOR_INITIAL_TRAINING = args.min_samples
    
    if args.once:
        # Single check for scheduler
        print("Running single training check...")
        check_and_retrain()
        print("Training check complete")
    else:
        # Continuous mode
        continuous_training_loop(args.interval)

if __name__ == "__main__":
    main()
