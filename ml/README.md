# Machine Learning Models for Traffic Prediction

## 🎯 What This Does

Trains ML models to predict traffic congestion 30 minutes in the future using engineered features.

## 📊 Model Architecture

**Model Type:** Random Forest Regressor

**Why Random Forest?**
- ✅ Handles non-linear patterns well
- ✅ Works with mixed feature types (continuous, categorical, boolean)
- ✅ Built-in feature importance
- ✅ Robust to outliers
- ✅ No feature scaling required
- ✅ Fast training and prediction

## 🔄 Training Pipeline

```
1. Load Data
   ↓
   Query ml_ready_features from database
   (only samples with complete features + target)
   
2. Prepare Features
   ↓
   - Handle missing values (median imputation)
   - Convert boolean features to numeric
   - Select 21 feature columns
   
3. Time-Based Split
   ↓
   - Training: Earlier data (80%)
   - Test: Most recent data (20%)
   ⚠️ Important: Never shuffle time series!
   
4. Train Model
   ↓
   Random Forest with 100 trees, max depth 20
   
5. Evaluate
   ↓
   - RMSE, MAE, R² on train & test sets
   - Feature importance analysis
   - Sample predictions
   
6. Save Model
   ↓
   - Model file: ml/models/rf_30min.pkl
   - Metadata: ml/models/rf_30min_metadata.json
```

## 📈 Evaluation Metrics

### **RMSE** (Root Mean Squared Error)
- Average prediction error (penalizes large errors)
- **Good**: < 0.15
- **Example**: RMSE=0.10 means predictions are off by ±0.10 congestion score on average

### **MAE** (Mean Absolute Error)
- Average absolute error
- **Good**: < 0.10
- **More interpretable** than RMSE

### **R²** (R-squared Score)
- How well model explains variance (0-1)
- **Good**: > 0.70
- **Example**: R²=0.85 means model explains 85% of congestion patterns

## 🚀 Usage

### Train Model

```powershell
python ml/train_rf.py
```

**Requirements:**
- Minimum 50 training samples (with complete features + target)
- Data spanning at least 30+ minutes

### Expected Output

```
============================================================
Traffic Congestion Prediction - Model Training
============================================================

Loading training data from database...
✓ Loaded 250 training samples
  Time range: 2025-11-23 08:00:00 to 2025-11-23 12:00:00
  Segments: 10

Preparing features...
✓ Feature matrix shape: (250, 21)

Splitting data (time-based split, 20% test)...
✓ Training set: 200 samples
✓ Test set: 50 samples

Training Random Forest model...
✓ Model trained successfully

============================================================
Model Evaluation
============================================================

📊 Performance Metrics:

Test Set:
  RMSE: 0.0823  ✓ Good
  MAE:  0.0651  ✓ Good
  R²:   0.8543  ✓ Good

🔍 Top 10 Most Important Features:
  lag_5min_speed                : 0.1842
  current_speed                 : 0.1523
  rolling_mean_15min_speed      : 0.1245
  speed_change_rate             : 0.0923
  hour_of_day                   : 0.0821
  ...

✓ Training Complete!
Model ready for predictions
```

## 🔍 Feature Importance

**Top features typically are:**
1. `lag_5min_speed` - Recent history matters most
2. `current_speed` - Current state is important
3. `rolling_mean_15min_speed` - Trends predict future
4. `speed_change_rate` - Rate of change indicates congestion building
5. `hour_of_day` - Time patterns are strong predictors

## 💡 Using Trained Model

### Load Model for Predictions

```python
from ml.train_rf import load_model
import pandas as pd

# Load trained model
model, metadata = load_model("rf_30min")

# Prepare features (same format as training)
features = pd.DataFrame({
    'current_speed': [25.0],
    'lag_5min_speed': [35.0],
    'rolling_mean_15min_speed': [40.0],
    'hour_of_day': [8],
    'is_rush_hour': [1],
    # ... all 21 features
})

# Predict
prediction = model.predict(features)
print(f"Predicted congestion in 30 min: {prediction[0]:.3f}")
```

## 📊 Model Performance Guidelines

| Metric | Good | Acceptable | Poor |
|--------|------|------------|------|
| RMSE   | < 0.10 | 0.10-0.20 | > 0.20 |
| MAE    | < 0.08 | 0.08-0.15 | > 0.15 |
| R²     | > 0.80 | 0.60-0.80 | < 0.60 |

## 🔧 Troubleshooting

**Error: Insufficient training data**
- Wait for more data (30+ minutes after starting producer)
- Run feature builder: `python processing/feature_builder.py`

**Low R² score (< 0.60)**
- Need more training data
- Check if features have enough variation
- Consider adding more features or segments

**High RMSE (> 0.20)**
- Model overfitting: Reduce `max_depth`
- Model underfitting: Increase `n_estimators`
- Data quality issues: Check for errors

## 🎓 Next Steps After Training

1. **Integrate with API** (Phase 4)
   - Serve predictions via FastAPI
   - Real-time congestion forecasts

2. **Improve Model**
   - Collect more data (days/weeks)
   - Add weather features
   - Try ensemble methods
   - Add LSTM for sequential patterns

3. **Monitor Performance**
   - Track prediction accuracy over time
   - Retrain periodically with new data
   - A/B test model versions

## 🧪 Advanced: Model Experimentation

```python
# Try different parameters
model = train_random_forest(
    X_train, y_train,
    n_estimators=200,  # More trees
    max_depth=30,      # Deeper trees
    random_state=42
)

# Try Gradient Boosting (often better but slower)
from sklearn.ensemble import GradientBoostingRegressor
model = GradientBoostingRegressor(n_estimators=100)
model.fit(X_train, y_train)
```

## 📁 Model Files

After training, you'll have:
- `ml/models/rf_30min.pkl` - Trained model (can be loaded with joblib)
- `ml/models/rf_30min_metadata.json` - Model info, metrics, feature names
