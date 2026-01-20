"""
Train demand prediction model on historical order data

Usage:
    python -m scripts.train_demand_model --output models/demand_model.pkl
"""
import argparse
import asyncio
from pathlib import Path
import pandas as pd
from loguru import logger
from sqlalchemy import select

from src.infrastructure.database import get_db_context
from src.infrastructure.models import OrderModel, ZoneModel
from src.ml.demand_predictor import DemandPredictor
from src.config import settings


async def load_training_data():
    """Load historical orders and zones from database"""
    logger.info("Loading training data from database...")
    
    async with get_db_context() as session:
        # Load orders
        result = await session.execute(
            select(OrderModel.id, OrderModel.zone_id, OrderModel.created_at)
        )
        orders = result.fetchall()
        orders_df = pd.DataFrame(
            [(o.id, o.zone_id, o.created_at) for o in orders],
            columns=['id', 'zone_id', 'created_at']
        )
        
        # Load zones
        result = await session.execute(
            select(ZoneModel.id, ZoneModel.area_km2, ZoneModel.population_density)
        )
        zones = result.fetchall()
        zones_df = pd.DataFrame(
            [(z.id, z.area_km2, z.population_density) for z in zones],
            columns=['id', 'area_km2', 'population_density']
        )
    
    logger.info(f"Loaded {len(orders_df)} orders and {len(zones_df)} zones")
    return orders_df, zones_df


async def main():
    parser = argparse.ArgumentParser(description="Train demand prediction model")
    parser.add_argument(
        '--output',
        type=str,
        default='data/models/demand_model.pkl',
        help='Output path for trained model'
    )
    parser.add_argument(
        '--n-estimators',
        type=int,
        default=200,
        help='Number of boosting rounds'
    )
    parser.add_argument(
        '--learning-rate',
        type=float,
        default=0.05,
        help='Learning rate'
    )
    parser.add_argument(
        '--cross-validate',
        action='store_true',
        help='Perform cross-validation'
    )
    
    args = parser.parse_args()
    output_path = Path(args.output)
    
    # Load data
    orders_df, zones_df = await load_training_data()
    
    # Initialize predictor
    predictor = DemandPredictor()
    
    # Cross-validation (optional)
    if args.cross_validate:
        logger.info("Running cross-validation...")
        cv_results = predictor.cross_validate(orders_df, zones_df, n_splits=5)
        logger.info(f"\nCross-validation results:\n{cv_results}")
        logger.info(f"Average MAE: {cv_results['mae'].mean():.2f} ± {cv_results['mae'].std():.2f}")
    
    # Train final model
    metrics = predictor.train(
        orders_df=orders_df,
        zones_df=zones_df,
        test_size=0.2,
        n_estimators=args.n_estimators,
        learning_rate=args.learning_rate,
        max_depth=7
    )
    
    logger.info(f"\nTraining metrics:")
    for key, value in metrics.items():
        logger.info(f"  {key}: {value}")
    
    # Feature importance
    importance = predictor.get_feature_importance(top_n=15)
    logger.info(f"\nTop 15 features:")
    logger.info(f"\n{importance}")
    
    # Save model
    predictor.save_model(output_path)
    logger.info(f"\n✅ Model successfully trained and saved to {output_path}")
    
    # Print summary
    logger.info(f"\n{'='*50}")
    logger.info("TRAINING SUMMARY")
    logger.info(f"{'='*50}")
    logger.info(f"Test MAE: {metrics['test_mae']:.2f} orders/hour")
    logger.info(f"Test RMSE: {metrics['test_rmse']:.2f} orders/hour")
    logger.info(f"Test R²: {metrics['test_r2']:.3f}")
    logger.info(f"Features: {metrics['n_features']}")
    logger.info(f"Training samples: {metrics['n_train_samples']:,}")
    logger.info(f"Model path: {output_path}")
    logger.info(f"{'='*50}")


if __name__ == '__main__':
    asyncio.run(main())
