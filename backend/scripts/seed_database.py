"""
Synthetic data generator for testing and ML training

Generates realistic delivery data with temporal and spatial patterns.
Simulates peak hours, weekend variations, and zone-specific characteristics.
"""
import asyncio
import random
from datetime import datetime, timedelta
from typing import List, Tuple

import click
from faker import Faker
from shapely.geometry import Point, Polygon
from shapely.ops import unary_union
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from src.domain.entities import CourierStatus, OrderStatus
from src.infrastructure.database import get_db_context
from src.infrastructure.models import CourierModel, OrderModel, ZoneModel

fake = Faker()


# Cluj-Napoca approximate bounding box
CLUJ_CENTER = (46.7712, 23.6236)
CLUJ_BOUNDS = {
    "min_lat": 46.7200,
    "max_lat": 46.8200,
    "min_lon": 23.5400,
    "max_lon": 23.7000,
}


def generate_zone_polygons(num_zones: int = 10) -> List[Tuple[str, Polygon, Point]]:
    """
    Generate non-overlapping zone polygons covering Cluj
    
    Returns:
        List of (zone_name, polygon, center_point) tuples
    """
    zones = []
    lat_step = (CLUJ_BOUNDS["max_lat"] - CLUJ_BOUNDS["min_lat"]) / (num_zones // 2)
    lon_step = (CLUJ_BOUNDS["max_lon"] - CLUJ_BOUNDS["min_lon"]) / 2
    
    zone_num = 1
    for i in range(num_zones // 2):
        for j in range(2):
            min_lat = CLUJ_BOUNDS["min_lat"] + i * lat_step
            max_lat = min_lat + lat_step
            min_lon = CLUJ_BOUNDS["min_lon"] + j * lon_step
            max_lon = min_lon + lon_step
            
            # Create polygon
            polygon = Polygon([
                (min_lon, min_lat),
                (max_lon, min_lat),
                (max_lon, max_lat),
                (min_lon, max_lat),
                (min_lon, min_lat),
            ])
            
            # Calculate center
            center = polygon.centroid
            
            # Zone names (Cluj districts/neighborhoods)
            zone_names = [
                "Centru", "Mărăști", "Gheorgheni", "Zorilor", "Grigorescu",
                "Andrei Mureșanu", "Bună Ziua", "Europa", "Iris", "Mănăștur"
            ]
            zone_name = zone_names[zone_num - 1] if zone_num <= len(zone_names) else f"Zone {zone_num}"
            
            zones.append((zone_name, polygon, center))
            zone_num += 1
    
    return zones


async def seed_zones(db: AsyncSession, num_zones: int = 10):
    """Create geographic zones"""
    click.echo(f"Creating {num_zones} zones...")
    
    zone_polygons = generate_zone_polygons(num_zones)
    zones_created = 0
    
    for zone_name, polygon, center in zone_polygons:
        # Check if zone already exists
        result = await db.execute(select(ZoneModel).where(ZoneModel.name == zone_name))
        if result.scalar_one_or_none():
            click.echo(f"  - Zone '{zone_name}' already exists, skipping")
            continue
        
        # Calculate area in km²
        # Rough approximation: 1 degree ≈ 111 km at this latitude
        area_km2 = polygon.area * 111 * 111 * 0.8  # Adjust for latitude
        
        # Population density varies by zone
        population_density = random.randint(2000, 8000)
        
        # Convert to WKT for PostGIS
        geometry_wkt = f"SRID=4326;{polygon.wkt}"
        
        zone = ZoneModel(
            name=zone_name,
            geometry=geometry_wkt,
            center_lat=center.y,
            center_lon=center.x,
            area_km2=area_km2,
            population_density=population_density,
            created_at=datetime.utcnow(),
        )
        db.add(zone)
        zones_created += 1
    
    await db.commit()
    click.echo(f"✓ Created {zones_created} zones")


async def seed_couriers(db: AsyncSession, num_couriers: int = 50):
    """Create delivery couriers"""
    click.echo(f"Creating {num_couriers} couriers...")
    
    # Get all zones for random assignment
    result = await db.execute(select(ZoneModel))
    zones = result.scalars().all()
    
    if not zones:
        click.echo("  ✗ No zones found! Create zones first.")
        return
    
    couriers_created = 0
    for i in range(num_couriers):
        # Check if courier exists
        phone = f"+4075{random.randint(1000000, 9999999)}"
        result = await db.execute(select(CourierModel).where(CourierModel.phone == phone))
        if result.scalar_one_or_none():
            continue
        
        # Assign to random zone
        zone = random.choice(zones)
        
        courier = CourierModel(
            name=fake.name(),
            phone=phone,
            email=f"courier{i+1}@smartdelivery.ro",
            status=CourierStatus.AVAILABLE,
            capacity=random.choice([15, 20, 25, 30]),
            current_lat=zone.center_lat + random.uniform(-0.01, 0.01),
            current_lon=zone.center_lon + random.uniform(-0.01, 0.01),
            zone_id=zone.id,
            created_at=datetime.utcnow(),
        )
        db.add(courier)
        couriers_created += 1
    
    await db.commit()
    click.echo(f"✓ Created {couriers_created} couriers")


async def seed_historical_orders(
    db: AsyncSession,
    days: int = 30,
    start_date: datetime = None
):
    """
    Generate historical orders with realistic temporal patterns
    
    Patterns:
    - Peak hours: 11-13, 18-20
    - Weekend spike: +30% orders
    - Zone-specific variations
    """
    if start_date is None:
        start_date = datetime.utcnow() - timedelta(days=days)
    
    click.echo(f"Generating {days} days of historical orders...")
    
    # Get all zones
    result = await db.execute(select(ZoneModel))
    zones = result.scalars().all()
    
    if not zones:
        click.echo("  ✗ No zones found!")
        return
    
    # Get all couriers
    result = await db.execute(select(CourierModel))
    couriers = result.scalars().all()
    
    total_orders = 0
    
    for day in range(days):
        current_date = start_date + timedelta(days=day)
        is_weekend = current_date.weekday() >= 5
        
        # Generate orders for operating hours (8 AM - 10 PM)
        for hour in range(8, 22):
            # Base orders per hour per zone
            base_orders = 3
            
            # Peak hour multiplier
            if hour in [11, 12, 13, 18, 19, 20]:
                multiplier = 2.5
            elif hour in [9, 10, 14, 15, 21]:
                multiplier = 1.5
            else:
                multiplier = 1.0
            
            # Weekend boost
            if is_weekend:
                multiplier *= 1.3
            
            for zone in zones:
                # Zone-specific variation (some zones are busier)
                zone_factor = random.uniform(0.7, 1.5)
                expected_orders = int(base_orders * multiplier * zone_factor)
                
                # Add random noise
                num_orders = max(0, int(random.gauss(expected_orders, expected_orders * 0.3)))
                
                for _ in range(num_orders):
                    # Random time within the hour
                    order_time = current_date.replace(hour=hour, minute=random.randint(0, 59))
                    
                    # Random location within zone bounds
                    delivery_lat = zone.center_lat + random.uniform(-0.02, 0.02)
                    delivery_lon = zone.center_lon + random.uniform(-0.02, 0.02)
                    
                    # Most orders are delivered quickly
                    is_delivered = random.random() < 0.95
                    status = OrderStatus.DELIVERED if is_delivered else OrderStatus.PENDING
                    
                    # Assign to random courier if delivered
                    courier_id = random.choice(couriers).id if is_delivered else None
                    
                    # Delivery time: prep + routing
                    pickup_time = order_time + timedelta(minutes=random.randint(10, 25))
                    delivery_time = pickup_time + timedelta(minutes=random.randint(15, 45)) if is_delivered else None
                    
                    order = OrderModel(
                        customer_name=fake.name(),
                        customer_phone=fake.phone_number(),
                        delivery_lat=delivery_lat,
                        delivery_lon=delivery_lon,
                        delivery_address=fake.address(),
                        zone_id=zone.id,
                        status=status,
                        created_at=order_time,
                        pickup_time=pickup_time if is_delivered else None,
                        delivery_time=delivery_time,
                        assigned_courier_id=courier_id,
                        estimated_prep_minutes=random.randint(10, 20),
                        priority=random.choices([1, 2, 3], weights=[0.7, 0.2, 0.1])[0],
                    )
                    db.add(order)
                    total_orders += 1
        
        # Commit daily to avoid memory issues
        await db.commit()
        click.echo(f"  ✓ Day {day + 1}/{days}: {current_date.strftime('%Y-%m-%d')}")
    
    click.echo(f"✓ Generated {total_orders:,} historical orders")


@click.command()
@click.option("--zones", default=10, help="Number of zones to create")
@click.option("--couriers", default=50, help="Number of couriers to create")
@click.option("--days", default=30, help="Days of historical orders")
@click.option(
    "--start-date",
    default=None,
    type=click.DateTime(formats=["%Y-%m-%d"]),
    help="Start date for historical data (default: 30 days ago)"
)
@click.option("--skip-zones", is_flag=True, help="Skip zone creation")
@click.option("--skip-couriers", is_flag=True, help="Skip courier creation")
@click.option("--skip-orders", is_flag=True, help="Skip order generation")
def seed_database(
    zones: int,
    couriers: int,
    days: int,
    start_date: datetime,
    skip_zones: bool,
    skip_couriers: bool,
    skip_orders: bool,
):
    """
    Seed database with synthetic data for development and ML training
    
    Example:
        python scripts/seed_database.py --zones=10 --couriers=50 --days=30
    """
    async def run():
        click.echo("=" * 60)
        click.echo("Smart Delivery System - Database Seeding")
        click.echo("=" * 60)
        
        async with get_db_context() as db:
            if not skip_zones:
                await seed_zones(db, zones)
            
            if not skip_couriers:
                await seed_couriers(db, couriers)
            
            if not skip_orders:
                await seed_historical_orders(db, days, start_date)
        
        click.echo("=" * 60)
        click.echo("✓ Database seeding completed successfully!")
        click.echo("=" * 60)
    
    asyncio.run(run())


if __name__ == "__main__":
    seed_database()
