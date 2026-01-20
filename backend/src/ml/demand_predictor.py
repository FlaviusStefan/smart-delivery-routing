"""
Demand prediction service using LightGBM

Predicts hourly order demand for each delivery zone
"""
import pickle
from datetime import datetime, timedelta
from pathlib import Path
from typing import Dict, List, Optional, Tuple
import numpy as np
import pandas as pd
from lightgbm import LGBMRegressor
from sklearn.model_selection import TimeSeriesSplit
from sklearn.metrics import mean_absolute_error, mean_squared_error, r2_score
from loguru import logger

from src.ml.feature_engineering import FeatureEngineer


class DemandPredictor:
    """
    LightGBM-based demand forecasting model
    """
    
    def __init__(self, model_path: Optional[Path] = None):
        """
        Initialize predictor
        
        Args:
            model_path: Path to saved model file. If None, creates new model.
        """
        self.model: Optional[LGBMRegressor] = None
        self.feature_engineer = FeatureEngineer()
        self.model_path = model_path
        self.feature_names: List[str] = []
        self.training_metadata: Dict = {}
        
        if model_path and model_path.exists():
            self.load_model(model_path)
    
    def train(
        self,
        orders_df: pd.DataFrame,
        zones_df: Optional[pd.DataFrame] = None,
        test_size: float = 0.2,
        n_estimators: int = 100,
        learning_rate: float = 0.1,
        max_depth: int = 7
    ) -> Dict:
        """
        Train demand prediction model
        
        Args:
            orders_df: Historical orders with created_at and zone_id
            zones_df: Zone characteristics (optional)
            test_size: Proportion for validation
            n_estimators: Number of boosting rounds
            learning_rate: LightGBM learning rate
            max_depth: Maximum tree depth
            
        Returns:
            Dictionary with training metrics
        """
        logger.info("Starting model training...")
        
        # Prepare features
        logger.info("Engineering features...")
        df = self.feature_engineer.prepare_features(
            orders_df,
            zones_df,
            include_lags=True,
            include_rolling=True
        )
        
        logger.info(f"Prepared {len(df)} training samples with {len(self.feature_engineer.feature_names)} features")
        
        # Split features and target
        self.feature_names = self.feature_engineer.feature_names
        X = df[self.feature_names]
        y = df['order_count']
        
        # Time-based train/test split
        split_idx = int(len(df) * (1 - test_size))
        X_train, X_test = X.iloc[:split_idx], X.iloc[split_idx:]
        y_train, y_test = y.iloc[:split_idx], y.iloc[split_idx:]
        
        logger.info(f"Train size: {len(X_train)}, Test size: {len(X_test)}")
        
        # Initialize and train model
        self.model = LGBMRegressor(
            n_estimators=n_estimators,
            learning_rate=learning_rate,
            max_depth=max_depth,
            num_leaves=31,
            min_child_samples=20,
            subsample=0.8,
            colsample_bytree=0.8,
            random_state=42,
            n_jobs=-1,
            verbose=-1
        )
        
        logger.info("Training LightGBM model...")
        self.model.fit(
            X_train,
            y_train,
            eval_set=[(X_test, y_test)],
            eval_metric='mae',
        )
        
        # Evaluate
        train_pred = self.model.predict(X_train)
        test_pred = self.model.predict(X_test)
        
        metrics = {
            'train_mae': mean_absolute_error(y_train, train_pred),
            'train_rmse': np.sqrt(mean_squared_error(y_train, train_pred)),
            'train_r2': r2_score(y_train, train_pred),
            'test_mae': mean_absolute_error(y_test, test_pred),
            'test_rmse': np.sqrt(mean_squared_error(y_test, test_pred)),
            'test_r2': r2_score(y_test, test_pred),
            'n_features': len(self.feature_names),
            'n_train_samples': len(X_train),
            'n_test_samples': len(X_test),
            'trained_at': datetime.utcnow().isoformat()
        }
        
        # Store metadata
        self.training_metadata = {
            'metrics': metrics,
            'feature_names': self.feature_names,
            'model_params': self.model.get_params()
        }
        
        logger.info(f"Training complete! Test MAE: {metrics['test_mae']:.2f}, Test R²: {metrics['test_r2']:.3f}")
        
        return metrics
    
    def predict_demand(
        self,
        target_datetime: datetime,
        zone_id: int,
        historical_data: pd.DataFrame
    ) -> float:
        """
        Predict order demand for specific time and zone
        
        Args:
            target_datetime: When to predict for (rounded to hour)
            zone_id: Zone to predict for
            historical_data: Recent hourly order counts for this zone
            
        Returns:
            Predicted order count (float)
        """
        if self.model is None:
            raise ValueError("Model not trained or loaded. Call train() first.")
        
        # Prepare features
        features = self.feature_engineer.prepare_prediction_features(
            target_datetime=target_datetime,
            zone_id=zone_id,
            historical_data=historical_data
        )
        
        # Ensure correct feature order
        feature_values = [features.get(name, 0) for name in self.feature_names]
        X = pd.DataFrame([feature_values], columns=self.feature_names)
        
        # Predict
        prediction = self.model.predict(X)[0]
        
        # Ensure non-negative
        return max(0, prediction)
    
    def predict_demand_batch(
        self,
        zone_ids: List[int],
        start_datetime: datetime,
        hours_ahead: int,
        historical_data_dict: Dict[int, pd.DataFrame]
    ) -> pd.DataFrame:
        """
        Predict demand for multiple zones and time periods
        
        Args:
            zone_ids: List of zone IDs
            start_datetime: Start of prediction window
            hours_ahead: Number of hours to predict
            historical_data_dict: Dict mapping zone_id to historical hourly data
            
        Returns:
            DataFrame with columns: zone_id, hour_timestamp, predicted_demand
        """
        predictions = []
        
        for hour_offset in range(hours_ahead):
            target_time = start_datetime + timedelta(hours=hour_offset)
            
            for zone_id in zone_ids:
                historical = historical_data_dict.get(zone_id, pd.DataFrame())
                
                pred = self.predict_demand(
                    target_datetime=target_time,
                    zone_id=zone_id,
                    historical_data=historical
                )
                
                predictions.append({
                    'zone_id': zone_id,
                    'hour_timestamp': target_time,
                    'predicted_demand': round(pred, 2)
                })
        
        return pd.DataFrame(predictions)
    
    def get_feature_importance(self, top_n: int = 20) -> pd.DataFrame:
        """
        Get feature importance from trained model
        
        Args:
            top_n: Number of top features to return
            
        Returns:
            DataFrame with feature names and importance scores
        """
        if self.model is None:
            raise ValueError("Model not trained. Call train() first.")
        
        importance_df = pd.DataFrame({
            'feature': self.feature_names,
            'importance': self.model.feature_importances_
        }).sort_values('importance', ascending=False)
        
        return importance_df.head(top_n)
    
    def save_model(self, path: Path):
        """
        Save trained model to disk
        
        Args:
            path: File path to save model
        """
        if self.model is None:
            raise ValueError("No model to save. Train model first.")
        
        path.parent.mkdir(parents=True, exist_ok=True)
        
        model_data = {
            'model': self.model,
            'feature_names': self.feature_names,
            'training_metadata': self.training_metadata
        }
        
        with open(path, 'wb') as f:
            pickle.dump(model_data, f)
        
        logger.info(f"Model saved to {path}")
    
    def load_model(self, path: Path):
        """
        Load trained model from disk
        
        Args:
            path: File path to load model from
        """
        if not path.exists():
            raise FileNotFoundError(f"Model file not found: {path}")
        
        with open(path, 'rb') as f:
            model_data = pickle.load(f)
        
        self.model = model_data['model']
        self.feature_names = model_data['feature_names']
        self.training_metadata = model_data.get('training_metadata', {})
        
        logger.info(f"Model loaded from {path}")
    
    def cross_validate(
        self,
        orders_df: pd.DataFrame,
        zones_df: Optional[pd.DataFrame] = None,
        n_splits: int = 5
    ) -> pd.DataFrame:
        """
        Perform time-series cross-validation
        
        Args:
            orders_df: Historical orders
            zones_df: Zone characteristics
            n_splits: Number of CV folds
            
        Returns:
            DataFrame with CV results for each fold
        """
        logger.info(f"Performing {n_splits}-fold time series cross-validation...")
        
        # Prepare features
        df = self.feature_engineer.prepare_features(orders_df, zones_df)
        X = df[self.feature_engineer.feature_names]
        y = df['order_count']
        
        tscv = TimeSeriesSplit(n_splits=n_splits)
        cv_results = []
        
        for fold, (train_idx, test_idx) in enumerate(tscv.split(X), 1):
            X_train, X_test = X.iloc[train_idx], X.iloc[test_idx]
            y_train, y_test = y.iloc[train_idx], y.iloc[test_idx]
            
            # Train fold model
            fold_model = LGBMRegressor(
                n_estimators=100,
                learning_rate=0.1,
                max_depth=7,
                random_state=42,
                verbose=-1
            )
            fold_model.fit(X_train, y_train)
            
            # Evaluate
            y_pred = fold_model.predict(X_test)
            
            cv_results.append({
                'fold': fold,
                'mae': mean_absolute_error(y_test, y_pred),
                'rmse': np.sqrt(mean_squared_error(y_test, y_pred)),
                'r2': r2_score(y_test, y_pred),
                'train_size': len(X_train),
                'test_size': len(X_test)
            })
            
            logger.info(f"Fold {fold}: MAE={cv_results[-1]['mae']:.2f}, R²={cv_results[-1]['r2']:.3f}")
        
        results_df = pd.DataFrame(cv_results)
        logger.info(f"CV Average MAE: {results_df['mae'].mean():.2f} ± {results_df['mae'].std():.2f}")
        
        return results_df
