"""
Feature engineering for demand prediction

Extracts temporal, spatial, and historical features from order data
"""
from datetime import datetime, timedelta
from typing import List, Dict, Any
import pandas as pd
import numpy as np


class FeatureEngineer:
    """
    Transforms raw order data into ML features
    """
    
    def __init__(self):
        self.feature_names = []
    
    def extract_temporal_features(self, df: pd.DataFrame) -> pd.DataFrame:
        """
        Extract time-based features from created_at timestamp
        
        Args:
            df: DataFrame with 'created_at' column
            
        Returns:
            DataFrame with additional temporal features
        """
        df = df.copy()
        
        # Ensure datetime type
        if not pd.api.types.is_datetime64_any_dtype(df['created_at']):
            df['created_at'] = pd.to_datetime(df['created_at'])
        
        # Time features
        df['hour'] = df['created_at'].dt.hour
        df['day_of_week'] = df['created_at'].dt.dayofweek  # 0=Monday, 6=Sunday
        df['day_of_month'] = df['created_at'].dt.day
        df['month'] = df['created_at'].dt.month
        df['is_weekend'] = (df['day_of_week'] >= 5).astype(int)
        
        # Business hours indicator
        df['is_business_hours'] = ((df['hour'] >= 9) & (df['hour'] <= 17)).astype(int)
        
        # Peak hours (lunch: 11-13, dinner: 18-20)
        df['is_lunch_time'] = ((df['hour'] >= 11) & (df['hour'] <= 13)).astype(int)
        df['is_dinner_time'] = ((df['hour'] >= 18) & (df['hour'] <= 20)).astype(int)
        df['is_peak_hours'] = (df['is_lunch_time'] | df['is_dinner_time']).astype(int)
        
        # Time of day categories
        df['time_of_day'] = pd.cut(
            df['hour'],
            bins=[0, 6, 12, 18, 24],
            labels=['night', 'morning', 'afternoon', 'evening'],
            include_lowest=True
        )
        
        return df
    
    def extract_zone_features(self, df: pd.DataFrame, zones_df: pd.DataFrame = None) -> pd.DataFrame:
        """
        Extract zone-based features
        
        Args:
            df: DataFrame with 'zone_id' column
            zones_df: Optional DataFrame with zone information (area, population_density)
            
        Returns:
            DataFrame with zone features
        """
        df = df.copy()
        
        if zones_df is not None:
            # Merge zone characteristics
            df = df.merge(
                zones_df[['id', 'area_km2', 'population_density']],
                left_on='zone_id',
                right_on='id',
                how='left',
                suffixes=('', '_zone')
            )
            df.drop('id_zone', axis=1, inplace=True, errors='ignore')
        
        return df
    
    def create_lag_features(
        self,
        df: pd.DataFrame,
        target_col: str = 'order_count',
        lags: List[int] = [1, 2, 3, 7, 14]
    ) -> pd.DataFrame:
        """
        Create lagged features for time series prediction
        
        Args:
            df: DataFrame sorted by time
            target_col: Column to create lags for
            lags: List of lag periods (in hours)
            
        Returns:
            DataFrame with lag features
        """
        df = df.copy()
        
        for lag in lags:
            df[f'{target_col}_lag_{lag}h'] = df.groupby('zone_id')[target_col].shift(lag)
        
        return df
    
    def create_rolling_features(
        self,
        df: pd.DataFrame,
        target_col: str = 'order_count',
        windows: List[int] = [3, 6, 12, 24]
    ) -> pd.DataFrame:
        """
        Create rolling window statistics
        
        Args:
            df: DataFrame sorted by time
            target_col: Column to compute statistics for
            windows: List of window sizes (in hours)
            
        Returns:
            DataFrame with rolling features
        """
        df = df.copy()
        
        for window in windows:
            # Rolling mean
            df[f'{target_col}_rolling_mean_{window}h'] = (
                df.groupby('zone_id')[target_col]
                .transform(lambda x: x.rolling(window, min_periods=1).mean())
            )
            
            # Rolling std
            df[f'{target_col}_rolling_std_{window}h'] = (
                df.groupby('zone_id')[target_col]
                .transform(lambda x: x.rolling(window, min_periods=1).std())
            )
            
            # Rolling max
            df[f'{target_col}_rolling_max_{window}h'] = (
                df.groupby('zone_id')[target_col]
                .transform(lambda x: x.rolling(window, min_periods=1).max())
            )
        
        return df
    
    def aggregate_orders_by_hour(self, orders_df: pd.DataFrame) -> pd.DataFrame:
        """
        Aggregate orders into hourly counts per zone
        
        Args:
            orders_df: Raw orders DataFrame with created_at and zone_id
            
        Returns:
            DataFrame with hourly order counts per zone
        """
        df = orders_df.copy()
        
        # Ensure datetime
        if not pd.api.types.is_datetime64_any_dtype(df['created_at']):
            df['created_at'] = pd.to_datetime(df['created_at'])
        
        # Round to hour
        df['hour_timestamp'] = df['created_at'].dt.floor('H')
        
        # Count orders per zone per hour
        hourly_counts = (
            df.groupby(['zone_id', 'hour_timestamp'])
            .size()
            .reset_index(name='order_count')
        )
        
        # Fill missing hours with 0 (important for time series)
        all_zones = df['zone_id'].unique()
        date_range = pd.date_range(
            start=df['created_at'].min().floor('H'),
            end=df['created_at'].max().ceil('H'),
            freq='H'
        )
        
        # Create complete grid
        zone_hour_grid = pd.MultiIndex.from_product(
            [all_zones, date_range],
            names=['zone_id', 'hour_timestamp']
        ).to_frame(index=False)
        
        # Merge and fill zeros
        complete_df = zone_hour_grid.merge(
            hourly_counts,
            on=['zone_id', 'hour_timestamp'],
            how='left'
        )
        complete_df['order_count'] = complete_df['order_count'].fillna(0)
        
        return complete_df
    
    def prepare_features(
        self,
        orders_df: pd.DataFrame,
        zones_df: pd.DataFrame = None,
        include_lags: bool = True,
        include_rolling: bool = True
    ) -> pd.DataFrame:
        """
        Complete feature engineering pipeline
        
        Args:
            orders_df: Raw orders data
            zones_df: Optional zone characteristics
            include_lags: Whether to include lag features
            include_rolling: Whether to include rolling features
            
        Returns:
            DataFrame ready for ML model training
        """
        # Aggregate to hourly level
        df = self.aggregate_orders_by_hour(orders_df)
        
        # Rename for feature extraction
        df['created_at'] = df['hour_timestamp']
        
        # Extract temporal features
        df = self.extract_temporal_features(df)
        
        # Extract zone features
        if zones_df is not None:
            df = self.extract_zone_features(df, zones_df)
        
        # Sort by zone and time for lag/rolling features
        df = df.sort_values(['zone_id', 'created_at']).reset_index(drop=True)
        
        # Create lag features
        if include_lags:
            df = self.create_lag_features(df)
        
        # Create rolling features
        if include_rolling:
            df = self.create_rolling_features(df)
        
        # Drop rows with NaN (from lags)
        df = df.dropna()
        
        # Store feature names
        self.feature_names = [
            col for col in df.columns
            if col not in ['created_at', 'hour_timestamp', 'order_count', 'zone_id', 'id', 'time_of_day']
        ]
        
        return df
    
    def prepare_prediction_features(
        self,
        target_datetime: datetime,
        zone_id: int,
        historical_data: pd.DataFrame
    ) -> Dict[str, Any]:
        """
        Prepare features for a single prediction point
        
        Args:
            target_datetime: When to predict for
            zone_id: Which zone to predict for
            historical_data: Past hourly order counts for this zone
            
        Returns:
            Dictionary of feature values
        """
        features = {}
        
        # Temporal features
        features['hour'] = target_datetime.hour
        features['day_of_week'] = target_datetime.weekday()
        features['day_of_month'] = target_datetime.day
        features['month'] = target_datetime.month
        features['is_weekend'] = int(target_datetime.weekday() >= 5)
        features['is_business_hours'] = int(9 <= target_datetime.hour <= 17)
        features['is_lunch_time'] = int(11 <= target_datetime.hour <= 13)
        features['is_dinner_time'] = int(18 <= target_datetime.hour <= 20)
        features['is_peak_hours'] = features['is_lunch_time'] or features['is_dinner_time']
        
        # Historical features (if available)
        if historical_data is not None and len(historical_data) > 0:
            hist = historical_data.sort_values('hour_timestamp', ascending=False)
            
            # Lag features
            for lag in [1, 2, 3, 7, 14]:
                if len(hist) >= lag:
                    features[f'order_count_lag_{lag}h'] = hist.iloc[lag - 1]['order_count']
                else:
                    features[f'order_count_lag_{lag}h'] = 0
            
            # Rolling features
            for window in [3, 6, 12, 24]:
                window_data = hist.head(window)['order_count']
                if len(window_data) > 0:
                    features[f'order_count_rolling_mean_{window}h'] = window_data.mean()
                    features[f'order_count_rolling_std_{window}h'] = window_data.std() if len(window_data) > 1 else 0
                    features[f'order_count_rolling_max_{window}h'] = window_data.max()
                else:
                    features[f'order_count_rolling_mean_{window}h'] = 0
                    features[f'order_count_rolling_std_{window}h'] = 0
                    features[f'order_count_rolling_max_{window}h'] = 0
        
        return features
