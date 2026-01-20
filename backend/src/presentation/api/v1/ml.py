"""
ML API endpoints for demand prediction
"""
from datetime import datetime, timedelta
from pathlib import Path
from typing import List, Optional
from fastapi import APIRouter, Depends, HTTPException, Query
from pydantic import BaseModel, Field
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession
import pandas as pd

from src.infrastructure.database import get_db_context
from src.infrastructure.models import OrderModel, ZoneModel
from src.infrastructure.dependencies import get_db
from src.ml.demand_predictor import DemandPredictor
from src.config import settings

router = APIRouter(prefix="/ml", tags=["Machine Learning"])

# Global model instance (loaded on startup)
_demand_model: Optional[DemandPredictor] = None


def get_demand_model() -> DemandPredictor:
    """Get loaded demand prediction model"""
    global _demand_model
    if _demand_model is None:
        model_path = Path(settings.demand_model_path)
        if not model_path.exists():
            raise HTTPException(
                status_code=503,
                detail="Demand model not trained yet. Train model first with: python -m scripts.train_demand_model"
            )
        _demand_model = DemandPredictor(model_path=model_path)
    return _demand_model


# Schemas
class DemandPredictionRequest(BaseModel):
    """Request for demand prediction"""
    zone_ids: List[int] = Field(..., description="Zone IDs to predict for")
    start_datetime: Optional[datetime] = Field(None, description="Start of prediction window (default: now)")
    hours_ahead: int = Field(default=24, ge=1, le=168, description="Number of hours to predict (max 1 week)")


class DemandPredictionResponse(BaseModel):
    """Single demand prediction"""
    zone_id: int
    hour_timestamp: datetime
    predicted_demand: float


class ModelInfo(BaseModel):
    """Information about trained model"""
    model_loaded: bool
    trained_at: Optional[str]
    test_mae: Optional[float]
    test_rmse: Optional[float]
    test_r2: Optional[float]
    n_features: Optional[int]
    n_train_samples: Optional[int]
    model_path: str


# Endpoints
@router.get("/model-info", response_model=ModelInfo)
async def get_model_info():
    """Get information about the demand prediction model"""
    try:
        model = get_demand_model()
        metadata = model.training_metadata.get('metrics', {})
        
        return ModelInfo(
            model_loaded=True,
            trained_at=metadata.get('trained_at'),
            test_mae=metadata.get('test_mae'),
            test_rmse=metadata.get('test_rmse'),
            test_r2=metadata.get('test_r2'),
            n_features=metadata.get('n_features'),
            n_train_samples=metadata.get('n_train_samples'),
            model_path=str(settings.demand_model_path)
        )
    except HTTPException:
        return ModelInfo(
            model_loaded=False,
            trained_at=None,
            test_mae=None,
            test_rmse=None,
            test_r2=None,
            n_features=None,
            n_train_samples=None,
            model_path=str(settings.demand_model_path)
        )


@router.post("/predict-demand", response_model=List[DemandPredictionResponse])
async def predict_demand(
    request: DemandPredictionRequest,
    session: AsyncSession = Depends(get_db)
):
    """
    Predict order demand for specified zones and time window
    
    Returns hourly predictions for each zone
    """
    model = get_demand_model()
    
    # Default to current time
    start_time = request.start_datetime or datetime.utcnow()
    start_time = start_time.replace(minute=0, second=0, microsecond=0)
    
    # Load historical data for each zone
    historical_data_dict = {}
    
    for zone_id in request.zone_ids:
        # Get last 7 days of hourly data
        lookback_start = start_time - timedelta(days=7)
        
        result = await session.execute(
            select(OrderModel.created_at)
            .where(OrderModel.zone_id == zone_id)
            .where(OrderModel.created_at >= lookback_start)
            .where(OrderModel.created_at < start_time)
        )
        orders = result.scalars().all()
        
        if orders:
            orders_df = pd.DataFrame({'created_at': orders})
            orders_df['created_at'] = pd.to_datetime(orders_df['created_at'])
            orders_df['hour_timestamp'] = orders_df['created_at'].dt.floor('H')
            
            # Count by hour
            hourly_counts = (
                orders_df.groupby('hour_timestamp')
                .size()
                .reset_index(name='order_count')
            )
            historical_data_dict[zone_id] = hourly_counts
        else:
            historical_data_dict[zone_id] = pd.DataFrame(columns=['hour_timestamp', 'order_count'])
    
    # Make predictions
    predictions_df = model.predict_demand_batch(
        zone_ids=request.zone_ids,
        start_datetime=start_time,
        hours_ahead=request.hours_ahead,
        historical_data_dict=historical_data_dict
    )
    
    # Convert to response format
    predictions = [
        DemandPredictionResponse(
            zone_id=row['zone_id'],
            hour_timestamp=row['hour_timestamp'],
            predicted_demand=row['predicted_demand']
        )
        for _, row in predictions_df.iterrows()
    ]
    
    return predictions


@router.get("/feature-importance")
async def get_feature_importance(top_n: int = Query(default=20, ge=1, le=50)):
    """Get feature importance from trained model"""
    model = get_demand_model()
    
    importance_df = model.get_feature_importance(top_n=top_n)
    
    return {
        "features": importance_df.to_dict(orient='records')
    }


@router.post("/train", status_code=202)
async def train_model():
    """
    Trigger model training (async task)
    
    Note: In production, this should be a background task or scheduled job
    """
    return {
        "message": "Model training not implemented via API. Use: python -m scripts.train_demand_model",
        "command": "cd backend && python -m scripts.train_demand_model --output data/models/demand_model.pkl"
    }
