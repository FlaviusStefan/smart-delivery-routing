# Machine Learning Pipeline Design

## Overview

This document details the complete ML pipeline for demand forecasting in the Smart Delivery Routing System.

**Goal**: Predict the number of delivery orders per zone per time window with sufficient accuracy to enable proactive courier allocation.

---

## 1. Problem Formulation

### 1.1 Supervised Learning Task

**Type**: Time-series regression

**Input**: Historical order data + contextual features  
**Output**: Predicted order count (continuous value)

**Formal Definition**:

$$
\hat{y}_{z,t} = f(X_{z,t})
$$

Where:
- $\hat{y}_{z,t}$: Predicted number of orders for zone $z$ at time $t$
- $X_{z,t}$: Feature vector (temporal, spatial, historical)
- $f$: Machine learning model

### 1.2 Prediction Horizon

- **Short-term**: 1-4 hours ahead (tactical allocation)
- **Medium-term**: 4-24 hours ahead (shift planning)
- **Long-term**: 1-7 days ahead (resource planning)

**Focus**: Short-term (1-hour windows) for real-time system

---

## 2. Data Pipeline

### 2.1 Data Flow

```
┌──────────────────┐
│ Raw Order Data   │
│ (PostgreSQL)     │
└────────┬─────────┘
         │
         ▼
┌──────────────────┐
│ Data Extraction  │
│ (SQL queries)    │
└────────┬─────────┘
         │
         ▼
┌──────────────────┐
│ Feature          │
│ Engineering      │
└────────┬─────────┘
         │
         ▼
┌──────────────────┐
│ Feature Store    │
│ (Parquet/DB)     │
└────────┬─────────┘
         │
         ├──────────────────┐
         │                  │
         ▼                  ▼
┌──────────────┐    ┌───────────────┐
│ Model        │    │ Real-time     │
│ Training     │    │ Inference     │
└──────┬───────┘    └───────┬───────┘
       │                    │
       ▼                    ▼
┌──────────────┐    ┌───────────────┐
│ Trained      │───▶│ Predictions   │
│ Model        │    │ (API/DB)      │
└──────────────┘    └───────────────┘
```

### 2.2 Data Extraction

```python
# backend/ml_service/infrastructure/data_extractor.py

from datetime import datetime, timedelta
from typing import List, Tuple
import pandas as pd
from sqlalchemy import select, func
from sqlalchemy.ext.asyncio import AsyncSession

class OrderDataExtractor:
    """Extract historical order data for ML training."""
    
    def __init__(self, session: AsyncSession):
        self.session = session
    
    async def extract_hourly_aggregates(
        self,
        start_date: datetime,
        end_date: datetime
    ) -> pd.DataFrame:
        """
        Extract hourly order counts per zone.
        
        Returns DataFrame with columns:
        - zone_id
        - hour_start (timestamp)
        - order_count
        """
        query = select(
            OrderModel.zone_id,
            func.date_trunc('hour', OrderModel.created_at).label('hour_start'),
            func.count(OrderModel.id).label('order_count')
        ).where(
            OrderModel.created_at >= start_date,
            OrderModel.created_at < end_date
        ).group_by(
            OrderModel.zone_id,
            func.date_trunc('hour', OrderModel.created_at)
        ).order_by('hour_start')
        
        result = await self.session.execute(query)
        df = pd.DataFrame(result.fetchall(), columns=['zone_id', 'hour_start', 'order_count'])
        return df
    
    async def extract_zone_features(self) -> pd.DataFrame:
        """Extract static zone features."""
        query = select(
            ZoneModel.id,
            ZoneModel.population_density,
            ZoneModel.commercial_density,
            func.ST_Area(ZoneModel.geometry).label('area')
        )
        
        result = await self.session.execute(query)
        df = pd.DataFrame(result.fetchall(), 
                         columns=['zone_id', 'population_density', 'commercial_density', 'area'])
        return df
```

---

## 3. Feature Engineering

### 3.1 Feature Categories

| Category | Features | Example | Rationale |
|----------|----------|---------|-----------|
| **Temporal** | Hour, day of week, month | hour=12, dow=1 | Clear daily/weekly patterns |
| **Cyclical** | sin/cos of hour, day | sin(2π×12/24) | Smooth cyclical encoding |
| **Lag** | Previous hours, days, weeks | orders_t-1, orders_t-168 | Autocorrelation |
| **Rolling** | Moving averages, std | rolling_mean_3h | Trend smoothing |
| **Calendar** | Holidays, events | is_holiday=True | Special day effects |
| **Spatial** | Zone density, area | pop_density=5000 | Geographic variation |
| **Weather** | Temperature, rain (optional) | temp=20°C | Weather impact |

### 3.2 Implementation

```python
# backend/ml_service/domain/features/feature_engineer.py

import numpy as np
import pandas as pd
from typing import List

class DemandFeatureEngineer:
    """Generate features for demand prediction."""
    
    def __init__(self):
        # Public holidays for Romania (example)
        self.holidays = [
            '2026-01-01', '2026-01-02',  # New Year
            '2026-04-19', '2026-04-20',  # Easter
            '2026-05-01',  # Labour Day
            '2026-12-25', '2026-12-26',  # Christmas
        ]
    
    def engineer_features(self, df: pd.DataFrame) -> pd.DataFrame:
        """
        Add engineered features to DataFrame.
        
        Input: DataFrame with columns [zone_id, hour_start, order_count]
        Output: DataFrame with additional feature columns
        """
        df = df.copy()
        
        # Temporal features
        df['hour'] = df['hour_start'].dt.hour
        df['day_of_week'] = df['hour_start'].dt.dayofweek
        df['day_of_month'] = df['hour_start'].dt.day
        df['month'] = df['hour_start'].dt.month
        df['is_weekend'] = (df['day_of_week'] >= 5).astype(int)
        
        # Cyclical encoding
        df['hour_sin'] = np.sin(2 * np.pi * df['hour'] / 24)
        df['hour_cos'] = np.cos(2 * np.pi * df['hour'] / 24)
        df['dow_sin'] = np.sin(2 * np.pi * df['day_of_week'] / 7)
        df['dow_cos'] = np.cos(2 * np.pi * df['day_of_week'] / 7)
        
        # Holiday indicator
        df['is_holiday'] = df['hour_start'].dt.date.astype(str).isin(self.holidays).astype(int)
        
        # Sort for lag features
        df = df.sort_values(['zone_id', 'hour_start']).reset_index(drop=True)
        
        # Lag features (per zone)
        for lag in [1, 2, 3, 24, 168]:  # 1h, 2h, 3h, 1d, 1w
            df[f'orders_lag_{lag}'] = df.groupby('zone_id')['order_count'].shift(lag)
        
        # Rolling features (per zone)
        for window in [3, 6, 24]:
            df[f'orders_rolling_mean_{window}h'] = (
                df.groupby('zone_id')['order_count']
                .transform(lambda x: x.rolling(window=window, min_periods=1).mean())
            )
            df[f'orders_rolling_std_{window}h'] = (
                df.groupby('zone_id')['order_count']
                .transform(lambda x: x.rolling(window=window, min_periods=1).std())
            )
        
        # Peak hour indicators
        df['is_lunch_peak'] = ((df['hour'] >= 12) & (df['hour'] <= 13)).astype(int)
        df['is_dinner_peak'] = ((df['hour'] >= 18) & (df['hour'] <= 20)).astype(int)
        
        return df
    
    def merge_zone_features(self, df: pd.DataFrame, zone_df: pd.DataFrame) -> pd.DataFrame:
        """Add static zone features."""
        return df.merge(zone_df, on='zone_id', how='left')
    
    def get_feature_names(self) -> List[str]:
        """Return list of feature column names."""
        return [
            'hour', 'day_of_week', 'day_of_month', 'month', 'is_weekend',
            'hour_sin', 'hour_cos', 'dow_sin', 'dow_cos',
            'is_holiday', 'is_lunch_peak', 'is_dinner_peak',
            'orders_lag_1', 'orders_lag_2', 'orders_lag_3', 'orders_lag_24', 'orders_lag_168',
            'orders_rolling_mean_3h', 'orders_rolling_mean_6h', 'orders_rolling_mean_24h',
            'orders_rolling_std_3h', 'orders_rolling_std_6h', 'orders_rolling_std_24h',
            'population_density', 'commercial_density', 'area'
        ]
```

### 3.3 Feature Importance Analysis

After training, analyze feature importance:

```python
def plot_feature_importance(model, feature_names: List[str], top_n: int = 20):
    """Plot feature importance for LightGBM."""
    import matplotlib.pyplot as plt
    
    importance = model.feature_importance(importance_type='gain')
    indices = np.argsort(importance)[::-1][:top_n]
    
    plt.figure(figsize=(10, 8))
    plt.barh(range(top_n), importance[indices])
    plt.yticks(range(top_n), [feature_names[i] for i in indices])
    plt.xlabel('Feature Importance (Gain)')
    plt.title('Top 20 Features for Demand Prediction')
    plt.tight_layout()
    plt.savefig('feature_importance.png')
```

---

## 4. Model Selection

### 4.1 Candidate Models

#### A. LightGBM (Primary)

**Pros**:
- Fast training and inference
- Handles categorical features natively
- Built-in feature importance
- Good performance on tabular data
- Low memory footprint

**Cons**:
- Less interpretable than linear models
- Requires careful hyperparameter tuning

**Hyperparameters**:
```python
lightgbm_params = {
    'objective': 'regression',
    'metric': 'mae',
    'num_leaves': 31,
    'learning_rate': 0.05,
    'feature_fraction': 0.8,
    'bagging_fraction': 0.8,
    'bagging_freq': 5,
    'min_data_in_leaf': 20,
    'max_depth': -1,
    'verbose': -1
}
```

#### B. Prophet (Comparison)

**Pros**:
- Designed for time-series with strong seasonality
- Handles missing data and outliers
- Interpretable components (trend, seasonality)

**Cons**:
- Slower than LightGBM
- Less flexible feature engineering
- Separate model per zone (doesn't share patterns)

**Configuration**:
```python
from prophet import Prophet

model = Prophet(
    yearly_seasonality=False,
    weekly_seasonality=True,
    daily_seasonality=True,
    seasonality_mode='multiplicative'
)
model.add_country_holidays(country_name='RO')  # Romania
```

#### C. LSTM (Optional Advanced)

**Pros**:
- Captures long-term dependencies
- Good for complex patterns

**Cons**:
- Requires more data
- Slower training
- Harder to tune
- Less interpretable

**Use Case**: Research comparison only

### 4.2 Ensemble Approach

Combine multiple models for robustness:

```python
class EnsembleForecaster:
    def __init__(self, models: List[BaseForecaster], weights: List[float]):
        self.models = models
        self.weights = np.array(weights) / np.sum(weights)  # Normalize
    
    def predict(self, X):
        predictions = np.array([model.predict(X) for model in self.models])
        return np.average(predictions, axis=0, weights=self.weights)
```

---

## 5. Model Training

### 5.1 Training Pipeline

```python
# backend/ml_service/application/train_model_usecase.py

from typing import Tuple
import lightgbm as lgb
import pandas as pd
from sklearn.model_selection import TimeSeriesSplit

class TrainModelUseCase:
    """Use case for training demand prediction model."""
    
    def __init__(
        self,
        data_extractor: OrderDataExtractor,
        feature_engineer: DemandFeatureEngineer,
        model_repository: ModelRepository
    ):
        self.data_extractor = data_extractor
        self.feature_engineer = feature_engineer
        self.model_repository = model_repository
    
    async def execute(
        self,
        start_date: datetime,
        end_date: datetime,
        test_size: float = 0.2,
        model_type: str = 'lightgbm'
    ) -> dict:
        """
        Train and evaluate demand prediction model.
        
        Returns: Dictionary with model metadata and metrics
        """
        # 1. Extract data
        df = await self.data_extractor.extract_hourly_aggregates(start_date, end_date)
        zone_df = await self.data_extractor.extract_zone_features()
        
        # 2. Engineer features
        df = self.feature_engineer.engineer_features(df)
        df = self.feature_engineer.merge_zone_features(df, zone_df)
        
        # 3. Handle missing values (from lag features)
        df = df.dropna()
        
        # 4. Split data (time-based)
        train_df, test_df = self._time_based_split(df, test_size)
        
        # 5. Prepare features and target
        feature_cols = self.feature_engineer.get_feature_names()
        X_train = train_df[feature_cols]
        y_train = train_df['order_count']
        X_test = test_df[feature_cols]
        y_test = test_df['order_count']
        
        # 6. Train model
        if model_type == 'lightgbm':
            model = self._train_lightgbm(X_train, y_train, X_test, y_test)
        elif model_type == 'prophet':
            model = self._train_prophet(train_df)
        else:
            raise ValueError(f"Unknown model type: {model_type}")
        
        # 7. Evaluate
        metrics = self._evaluate(model, X_test, y_test)
        
        # 8. Save model
        model_version = f"{model_type}_v{datetime.now().strftime('%Y%m%d_%H%M%S')}"
        await self.model_repository.save(
            model=model,
            version=model_version,
            metrics=metrics,
            feature_names=feature_cols
        )
        
        return {
            'model_version': model_version,
            'metrics': metrics,
            'training_samples': len(train_df),
            'test_samples': len(test_df)
        }
    
    def _time_based_split(self, df: pd.DataFrame, test_size: float) -> Tuple[pd.DataFrame, pd.DataFrame]:
        """Split data chronologically."""
        split_idx = int(len(df) * (1 - test_size))
        return df.iloc[:split_idx], df.iloc[split_idx:]
    
    def _train_lightgbm(self, X_train, y_train, X_test, y_test):
        """Train LightGBM model with early stopping."""
        train_data = lgb.Dataset(X_train, label=y_train)
        test_data = lgb.Dataset(X_test, label=y_test, reference=train_data)
        
        params = {
            'objective': 'regression',
            'metric': 'mae',
            'num_leaves': 31,
            'learning_rate': 0.05,
            'feature_fraction': 0.8,
            'bagging_fraction': 0.8,
            'bagging_freq': 5,
            'verbose': -1
        }
        
        model = lgb.train(
            params,
            train_data,
            num_boost_round=1000,
            valid_sets=[train_data, test_data],
            valid_names=['train', 'test'],
            callbacks=[
                lgb.early_stopping(stopping_rounds=50),
                lgb.log_evaluation(period=100)
            ]
        )
        
        return model
    
    def _evaluate(self, model, X_test, y_test) -> dict:
        """Calculate evaluation metrics."""
        from sklearn.metrics import mean_absolute_error, mean_squared_error
        
        y_pred = model.predict(X_test)
        
        mae = mean_absolute_error(y_test, y_pred)
        rmse = np.sqrt(mean_squared_error(y_test, y_pred))
        mape = np.mean(np.abs((y_test - y_pred) / (y_test + 1))) * 100  # +1 to avoid division by zero
        
        # Coverage metric: % predictions within ±20% of actual
        within_20_pct = np.mean(np.abs(y_test - y_pred) <= (0.2 * y_test))
        
        return {
            'mae': float(mae),
            'rmse': float(rmse),
            'mape': float(mape),
            'coverage_20': float(within_20_pct)
        }
```

### 5.2 Cross-Validation

For robust evaluation:

```python
def cross_validate_time_series(df: pd.DataFrame, n_splits: int = 5):
    """Time-series cross-validation."""
    tscv = TimeSeriesSplit(n_splits=n_splits)
    
    scores = []
    for train_idx, test_idx in tscv.split(df):
        train_df = df.iloc[train_idx]
        test_df = df.iloc[test_idx]
        
        # Train and evaluate
        # ... (same as above)
        
        scores.append({'mae': mae, 'rmse': rmse})
    
    return pd.DataFrame(scores)
```

---

## 6. Model Inference

### 6.1 Real-Time Prediction

```python
# backend/ml_service/application/predict_demand_usecase.py

class PredictDemandUseCase:
    """Use case for predicting demand."""
    
    def __init__(
        self,
        model_repository: ModelRepository,
        feature_engineer: DemandFeatureEngineer,
        data_extractor: OrderDataExtractor
    ):
        self.model_repository = model_repository
        self.feature_engineer = feature_engineer
        self.data_extractor = data_extractor
    
    async def execute(
        self,
        zone_id: int,
        target_time: datetime,
        model_version: Optional[str] = None
    ) -> dict:
        """
        Predict demand for a specific zone and time.
        
        Returns: Prediction with confidence interval
        """
        # 1. Load model
        model = await self.model_repository.load_active() if not model_version else await self.model_repository.load(model_version)
        
        # 2. Build feature vector
        features = await self._build_features(zone_id, target_time)
        
        # 3. Predict
        prediction = model.predict([features])[0]
        
        # 4. Calculate confidence interval (if supported)
        confidence_interval = self._calculate_confidence_interval(model, features)
        
        # 5. Save prediction to database
        await self._save_prediction(zone_id, target_time, prediction, model.version)
        
        return {
            'zone_id': zone_id,
            'target_time': target_time.isoformat(),
            'predicted_orders': float(prediction),
            'confidence_interval': confidence_interval,
            'model_version': model.version
        }
    
    async def _build_features(self, zone_id: int, target_time: datetime) -> np.ndarray:
        """Build feature vector for prediction."""
        # Extract recent historical data
        start_time = target_time - timedelta(days=7)
        df = await self.data_extractor.extract_hourly_aggregates(start_time, target_time)
        zone_df = await self.data_extractor.extract_zone_features()
        
        # Engineer features
        df = self.feature_engineer.engineer_features(df)
        df = self.feature_engineer.merge_zone_features(df, zone_df)
        
        # Filter to target zone and most recent row
        df = df[df['zone_id'] == zone_id].sort_values('hour_start').tail(1)
        
        feature_cols = self.feature_engineer.get_feature_names()
        return df[feature_cols].values[0]
```

### 6.2 Batch Prediction

For generating predictions for all zones/times:

```python
async def batch_predict(
    self,
    zone_ids: List[int],
    start_time: datetime,
    end_time: datetime,
    interval_hours: int = 1
) -> pd.DataFrame:
    """Generate predictions for multiple zones and time windows."""
    predictions = []
    
    current_time = start_time
    while current_time < end_time:
        for zone_id in zone_ids:
            result = await self.execute(zone_id, current_time)
            predictions.append(result)
        
        current_time += timedelta(hours=interval_hours)
    
    return pd.DataFrame(predictions)
```

---

## 7. Model Evaluation

### 7.1 Offline Evaluation

**Metrics**:

```python
def calculate_metrics(y_true: np.ndarray, y_pred: np.ndarray) -> dict:
    """Calculate comprehensive evaluation metrics."""
    mae = mean_absolute_error(y_true, y_pred)
    rmse = np.sqrt(mean_squared_error(y_true, y_pred))
    mape = np.mean(np.abs((y_true - y_pred) / (y_true + 1))) * 100
    
    # R² score
    r2 = r2_score(y_true, y_pred)
    
    # Quantile losses
    quantiles = [0.1, 0.5, 0.9]
    quantile_losses = {
        f'q{int(q*100)}': quantile_loss(y_true, y_pred, q)
        for q in quantiles
    }
    
    return {
        'mae': mae,
        'rmse': rmse,
        'mape': mape,
        'r2': r2,
        **quantile_losses
    }

def quantile_loss(y_true, y_pred, quantile):
    """Quantile loss for asymmetric penalties."""
    error = y_true - y_pred
    return np.mean(np.maximum(quantile * error, (quantile - 1) * error))
```

### 7.2 Online Evaluation

Monitor prediction accuracy in production:

```python
async def evaluate_recent_predictions(
    self,
    days: int = 7
) -> dict:
    """Evaluate predictions made in the last N days."""
    # Query predictions with actual values
    query = select(DemandPredictionModel).where(
        DemandPredictionModel.created_at >= datetime.now() - timedelta(days=days),
        DemandPredictionModel.actual_orders.isnot(None)
    )
    
    predictions = await self.session.execute(query)
    df = pd.DataFrame([
        {
            'predicted': p.predicted_orders,
            'actual': p.actual_orders,
            'zone_id': p.zone_id
        }
        for p in predictions.scalars()
    ])
    
    metrics = calculate_metrics(df['actual'], df['predicted'])
    
    # Per-zone metrics
    zone_metrics = df.groupby('zone_id').apply(
        lambda x: calculate_metrics(x['actual'], x['predicted'])
    ).to_dict()
    
    return {
        'overall': metrics,
        'per_zone': zone_metrics
    }
```

---

## 8. Model Monitoring & Retraining

### 8.1 Drift Detection

```python
def detect_drift(recent_predictions: pd.DataFrame, threshold: float = 0.15) -> bool:
    """Detect if model performance has degraded."""
    recent_mae = mean_absolute_error(recent_predictions['actual'], recent_predictions['predicted'])
    
    # Compare to historical baseline
    baseline_mae = 2.5  # From training
    
    drift_ratio = (recent_mae - baseline_mae) / baseline_mae
    
    return drift_ratio > threshold
```

### 8.2 Retraining Strategy

**Trigger retraining when**:
- MAE increases > 15%
- Every 7 days (rolling window)
- New data patterns (holidays, events)

```python
class RetrainingScheduler:
    async def should_retrain(self) -> bool:
        """Determine if model should be retrained."""
        # Check last training date
        last_model = await self.model_repository.get_active_model()
        days_since_training = (datetime.now() - last_model.trained_at).days
        
        if days_since_training >= 7:
            return True
        
        # Check performance drift
        recent_metrics = await self.evaluate_recent_predictions(days=3)
        if detect_drift(recent_metrics):
            return True
        
        return False
```

---

## 9. Model Deployment

### 9.1 Model Versioning

```python
class ModelRepository:
    """Persist and retrieve trained models."""
    
    async def save(
        self,
        model,
        version: str,
        metrics: dict,
        feature_names: List[str]
    ):
        """Save model to disk and metadata to database."""
        import joblib
        
        # Save model file
        model_path = f"models/{version}.pkl"
        joblib.dump(model, model_path)
        
        # Save metadata
        model_record = MLModelModel(
            name="demand_forecaster",
            version=version,
            model_type="lightgbm",
            hyperparameters={},  # Extract from model
            training_metrics=metrics,
            is_active=False
        )
        self.session.add(model_record)
        await self.session.commit()
    
    async def load(self, version: str):
        """Load model from disk."""
        import joblib
        return joblib.load(f"models/{version}.pkl")
    
    async def activate(self, version: str):
        """Set a model as active for production."""
        # Deactivate all models
        await self.session.execute(
            update(MLModelModel).values(is_active=False)
        )
        
        # Activate specified model
        await self.session.execute(
            update(MLModelModel)
            .where(MLModelModel.version == version)
            .values(is_active=True)
        )
        await self.session.commit()
```

### 9.2 A/B Testing

```python
class ABTestingService:
    """Compare two models in production."""
    
    async def split_traffic(
        self,
        model_a_version: str,
        model_b_version: str,
        split_ratio: float = 0.5
    ):
        """Route X% of requests to model B."""
        import random
        
        if random.random() < split_ratio:
            return await self.model_repo.load(model_b_version)
        else:
            return await self.model_repo.load(model_a_version)
```

---

## 10. Optimization & Performance

### 10.1 Inference Optimization

```python
# Cache predictions
from functools import lru_cache

@lru_cache(maxsize=1000)
def get_cached_prediction(zone_id: int, target_time: str, model_version: str):
    """Cache predictions for repeated requests."""
    pass
```

### 10.2 Feature Computation

Pre-compute static features:

```sql
-- Materialized view for zone features
CREATE MATERIALIZED VIEW zone_features_mv AS
SELECT 
    id as zone_id,
    population_density,
    commercial_density,
    ST_Area(geometry::geography) / 1000000 as area_km2
FROM zones;

CREATE INDEX idx_zone_features_mv ON zone_features_mv(zone_id);
```

---

*This ML pipeline provides a production-ready, academically rigorous approach to demand forecasting.*
