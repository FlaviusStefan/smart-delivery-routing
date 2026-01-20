# Data Models & Database Schema

## Overview

This document provides a detailed specification of the data models, database schema, and data generation strategies for the Smart Delivery Routing System.

---

## 1. Entity Relationship Diagram

```
┌─────────────┐
│   Zones     │
└──────┬──────┘
       │
       │ 1:N
       │
┌──────▼──────┐      ┌─────────────┐
│   Orders    │──────│  Couriers   │
│             │ N:1  └──────┬──────┘
└──────┬──────┘            │
       │                    │ 1:N
       │ 1:N                │
       │              ┌─────▼─────┐
       │              │   Routes  │
       │              └─────┬─────┘
       │                    │ 1:N
       │              ┌─────▼─────────┐
       └─────────────▶│ Route Stops   │
                      └───────────────┘

┌─────────────────┐
│ Demand          │
│ Predictions     │──────┐
└─────────────────┘      │
                         │ N:1
┌─────────────────┐      │
│ Courier         │      │
│ Allocations     │──────┤
└─────────────────┘      │
                         │
┌─────────────────┐      │
│ ML Models       │──────┘
└─────────────────┘

┌─────────────────┐
│ Simulation Runs │
└─────────────────┘
```

---

## 2. Core Entities

### 2.1 Zone

**Purpose**: Geographic service areas for demand aggregation and courier assignment.

**Python Domain Model**:

```python
from dataclasses import dataclass
from datetime import datetime
from shapely.geometry import Polygon
from typing import Optional

@dataclass
class Zone:
    id: int
    name: str
    geometry: Polygon
    population_density: Optional[float]
    commercial_density: Optional[float]
    created_at: datetime
    
    def contains_point(self, lat: float, lon: float) -> bool:
        """Check if point is within zone."""
        from shapely.geometry import Point
        return self.geometry.contains(Point(lon, lat))
    
    def get_area_km2(self) -> float:
        """Calculate zone area in square kilometers."""
        # Assuming WGS84 coordinates
        from pyproj import Geod
        geod = Geod(ellps="WGS84")
        area, _ = geod.geometry_area_perimeter(self.geometry)
        return abs(area) / 1_000_000  # Convert m² to km²
```

**SQLAlchemy Model**:

```python
from sqlalchemy import Column, Integer, String, Float, DateTime
from sqlalchemy.sql import func
from geoalchemy2 import Geometry

class ZoneModel(Base):
    __tablename__ = 'zones'
    
    id = Column(Integer, primary_key=True)
    name = Column(String(100), nullable=False)
    geometry = Column(Geometry('POLYGON', srid=4326), nullable=False)
    population_density = Column(Float)
    commercial_density = Column(Float)
    created_at = Column(DateTime, server_default=func.now())
```

**Example Zones** (for a city like Cluj-Napoca):

| Zone ID | Name | Description |
|---------|------|-------------|
| 1 | City Center | High commercial density, office buildings |
| 2 | Residential West | Apartment complexes, low commercial |
| 3 | University Area | Student population, cafes, restaurants |
| 4 | Industrial East | Warehouses, factories |
| 5 | Suburban North | Low density, residential homes |

---

### 2.2 Courier

**Purpose**: Delivery personnel with vehicle capacity and real-time status.

**Python Domain Model**:

```python
from enum import Enum
from typing import Optional, Tuple

class CourierStatus(str, Enum):
    OFFLINE = "offline"
    AVAILABLE = "available"
    BUSY = "busy"

class VehicleType(str, Enum):
    BIKE = "bike"
    SCOOTER = "scooter"
    CAR = "car"
    VAN = "van"

@dataclass
class Courier:
    id: int
    name: str
    phone: str
    vehicle_type: VehicleType
    max_capacity: int
    status: CourierStatus
    current_location: Optional[Tuple[float, float]]  # (lat, lon)
    current_zone_id: Optional[int]
    created_at: datetime
    
    def can_handle_orders(self, order_count: int) -> bool:
        """Check if courier has capacity."""
        return order_count <= self.max_capacity
    
    def distance_to(self, lat: float, lon: float) -> float:
        """Haversine distance to point (in meters)."""
        if not self.current_location:
            return float('inf')
        # Implementation using haversine formula
        from haversine import haversine, Unit
        return haversine(self.current_location, (lat, lon), unit=Unit.METERS)
```

**SQLAlchemy Model**:

```python
class CourierModel(Base):
    __tablename__ = 'couriers'
    
    id = Column(Integer, primary_key=True)
    name = Column(String(100), nullable=False)
    phone = Column(String(20))
    vehicle_type = Column(String(20), nullable=False)
    max_capacity = Column(Integer, default=10)
    status = Column(String(20), default='offline')
    current_location = Column(Geometry('POINT', srid=4326))
    current_zone_id = Column(Integer, ForeignKey('zones.id'))
    created_at = Column(DateTime, server_default=func.now())
```

**Vehicle Capacity**:

| Vehicle | Max Orders | Speed (avg) | Cost/km |
|---------|-----------|-------------|---------|
| Bike | 5 | 15 km/h | €0.10 |
| Scooter | 10 | 30 km/h | €0.20 |
| Car | 15 | 40 km/h | €0.50 |
| Van | 30 | 35 km/h | €0.80 |

---

### 2.3 Order

**Purpose**: Delivery request from customer with pickup/delivery locations.

**Python Domain Model**:

```python
from enum import Enum

class OrderStatus(str, Enum):
    PENDING = "pending"
    ASSIGNED = "assigned"
    IN_TRANSIT = "in_transit"
    DELIVERED = "delivered"
    CANCELLED = "cancelled"

@dataclass
class Order:
    id: int
    customer_id: int
    pickup_location: Tuple[float, float]  # (lat, lon)
    delivery_location: Tuple[float, float]
    zone_id: int
    created_at: datetime
    scheduled_delivery_time: Optional[datetime]
    actual_delivery_time: Optional[datetime]
    status: OrderStatus
    assigned_courier_id: Optional[int]
    assigned_route_id: Optional[int]
    priority: int = 0
    
    def get_delivery_time_seconds(self) -> Optional[float]:
        """Calculate actual delivery duration."""
        if self.actual_delivery_time and self.created_at:
            return (self.actual_delivery_time - self.created_at).total_seconds()
        return None
    
    def is_late(self, threshold_minutes: int = 45) -> bool:
        """Check if delivery exceeded threshold."""
        duration = self.get_delivery_time_seconds()
        return duration and duration > (threshold_minutes * 60)
```

**SQLAlchemy Model**:

```python
class OrderModel(Base):
    __tablename__ = 'orders'
    
    id = Column(Integer, primary_key=True)
    customer_id = Column(Integer)
    pickup_location = Column(Geometry('POINT', srid=4326), nullable=False)
    delivery_location = Column(Geometry('POINT', srid=4326), nullable=False)
    zone_id = Column(Integer, ForeignKey('zones.id'))
    created_at = Column(DateTime, nullable=False)
    scheduled_delivery_time = Column(DateTime)
    actual_delivery_time = Column(DateTime)
    status = Column(String(20), default='pending')
    assigned_courier_id = Column(Integer, ForeignKey('couriers.id'))
    assigned_route_id = Column(Integer)
    priority = Column(Integer, default=0)
```

---

### 2.4 Route

**Purpose**: Optimized multi-stop delivery path for a courier.

**Python Domain Model**:

```python
from typing import List
from shapely.geometry import LineString

class OptimizationMethod(str, Enum):
    GREEDY = "greedy"
    ORTOOLS = "ortools"
    GENETIC = "genetic"

class RouteStatus(str, Enum):
    PLANNED = "planned"
    IN_PROGRESS = "in_progress"
    COMPLETED = "completed"
    CANCELLED = "cancelled"

@dataclass
class Route:
    id: int
    courier_id: int
    created_at: datetime
    status: RouteStatus
    optimization_method: OptimizationMethod
    total_distance: float  # meters
    estimated_duration: float  # seconds
    actual_duration: Optional[float]
    route_geometry: Optional[LineString]
    stops: List['RouteStop'] = field(default_factory=list)
    
    def get_average_speed_kmh(self) -> Optional[float]:
        """Calculate average speed."""
        if self.actual_duration and self.total_distance:
            km = self.total_distance / 1000
            hours = self.actual_duration / 3600
            return km / hours if hours > 0 else None
        return None
    
    def get_stop_count(self) -> int:
        return len(self.stops)
```

**SQLAlchemy Model**:

```python
class RouteModel(Base):
    __tablename__ = 'routes'
    
    id = Column(Integer, primary_key=True)
    courier_id = Column(Integer, ForeignKey('couriers.id'))
    created_at = Column(DateTime, server_default=func.now())
    status = Column(String(20), default='planned')
    optimization_method = Column(String(50))
    total_distance = Column(Float)
    estimated_duration = Column(Float)
    actual_duration = Column(Float)
    route_geometry = Column(Geometry('LINESTRING', srid=4326))
```

---

### 2.5 RouteStop

**Purpose**: Individual stop in a route (order delivery).

**Python Domain Model**:

```python
@dataclass
class RouteStop:
    id: int
    route_id: int
    order_id: int
    stop_sequence: int  # 1, 2, 3, ...
    estimated_arrival: Optional[datetime]
    actual_arrival: Optional[datetime]
    
    def get_delay_minutes(self) -> Optional[float]:
        """Calculate delay compared to estimate."""
        if self.actual_arrival and self.estimated_arrival:
            delta = (self.actual_arrival - self.estimated_arrival).total_seconds()
            return delta / 60
        return None
```

**SQLAlchemy Model**:

```python
class RouteStopModel(Base):
    __tablename__ = 'route_stops'
    
    id = Column(Integer, primary_key=True)
    route_id = Column(Integer, ForeignKey('routes.id', ondelete='CASCADE'))
    order_id = Column(Integer, ForeignKey('orders.id'))
    stop_sequence = Column(Integer, nullable=False)
    estimated_arrival = Column(DateTime)
    actual_arrival = Column(DateTime)
    
    __table_args__ = (
        UniqueConstraint('route_id', 'stop_sequence'),
    )
```

---

### 2.6 DemandPrediction

**Purpose**: ML model forecast for future order volume.

**Python Domain Model**:

```python
@dataclass
class DemandPrediction:
    id: int
    zone_id: int
    prediction_time: datetime  # When forecast was made
    target_time: datetime      # Time window being predicted
    predicted_orders: float
    actual_orders: Optional[int]
    model_version: str
    features: dict  # JSON of input features
    created_at: datetime
    
    def get_error(self) -> Optional[float]:
        """Calculate prediction error (MAE)."""
        if self.actual_orders is not None:
            return abs(self.predicted_orders - self.actual_orders)
        return None
    
    def get_percentage_error(self) -> Optional[float]:
        """Calculate MAPE."""
        if self.actual_orders and self.actual_orders > 0:
            return 100 * abs(self.predicted_orders - self.actual_orders) / self.actual_orders
        return None
```

**SQLAlchemy Model**:

```python
from sqlalchemy.dialects.postgresql import JSONB

class DemandPredictionModel(Base):
    __tablename__ = 'demand_predictions'
    
    id = Column(Integer, primary_key=True)
    zone_id = Column(Integer, ForeignKey('zones.id'))
    prediction_time = Column(DateTime, nullable=False)
    target_time = Column(DateTime, nullable=False)
    predicted_orders = Column(Float, nullable=False)
    actual_orders = Column(Integer)
    model_version = Column(String(50))
    features = Column(JSONB)
    created_at = Column(DateTime, server_default=func.now())
```

---

### 2.7 CourierAllocation

**Purpose**: Historical record of courier-to-zone assignments.

**Python Domain Model**:

```python
class AllocationMethod(str, Enum):
    DEMAND_BASED = "demand_based"
    MANUAL = "manual"
    PROXIMITY = "proximity"

@dataclass
class CourierAllocation:
    id: int
    courier_id: int
    zone_id: int
    start_time: datetime
    end_time: Optional[datetime]
    allocation_method: AllocationMethod
    predicted_demand: Optional[float]
    actual_orders_served: Optional[int]
    
    def get_duration_hours(self) -> Optional[float]:
        """Calculate allocation duration."""
        if self.end_time:
            delta = (self.end_time - self.start_time).total_seconds()
            return delta / 3600
        return None
```

**SQLAlchemy Model**:

```python
class CourierAllocationModel(Base):
    __tablename__ = 'courier_allocations'
    
    id = Column(Integer, primary_key=True)
    courier_id = Column(Integer, ForeignKey('couriers.id'))
    zone_id = Column(Integer, ForeignKey('zones.id'))
    start_time = Column(DateTime, nullable=False)
    end_time = Column(DateTime)
    allocation_method = Column(String(50))
    predicted_demand = Column(Float)
    actual_orders_served = Column(Integer)
```

---

### 2.8 MLModel

**Purpose**: Metadata for trained ML models.

**Python Domain Model**:

```python
@dataclass
class MLModel:
    id: int
    name: str
    version: str
    model_type: str  # lightgbm, prophet, lstm
    hyperparameters: dict
    training_metrics: dict  # MAE, RMSE, etc.
    trained_at: datetime
    is_active: bool
    
    def get_metric(self, name: str) -> Optional[float]:
        """Retrieve specific training metric."""
        return self.training_metrics.get(name)
```

**SQLAlchemy Model**:

```python
class MLModelModel(Base):
    __tablename__ = 'ml_models'
    
    id = Column(Integer, primary_key=True)
    name = Column(String(100), nullable=False)
    version = Column(String(50), nullable=False)
    model_type = Column(String(50))
    hyperparameters = Column(JSONB)
    training_metrics = Column(JSONB)
    trained_at = Column(DateTime, server_default=func.now())
    is_active = Column(Boolean, default=False)
    
    __table_args__ = (
        UniqueConstraint('name', 'version'),
    )
```

---

### 2.9 SimulationRun

**Purpose**: Results of what-if scenario simulations.

**Python Domain Model**:

```python
@dataclass
class SimulationRun:
    id: int
    name: str
    scenario_config: dict  # Parameters varied
    start_time: datetime
    end_time: datetime
    baseline_metrics: dict
    optimized_metrics: dict
    created_at: datetime
    
    def get_improvement(self, metric: str) -> Optional[float]:
        """Calculate % improvement for a metric."""
        baseline = self.baseline_metrics.get(metric)
        optimized = self.optimized_metrics.get(metric)
        if baseline and optimized and baseline > 0:
            return 100 * (baseline - optimized) / baseline
        return None
```

**SQLAlchemy Model**:

```python
class SimulationRunModel(Base):
    __tablename__ = 'simulation_runs'
    
    id = Column(Integer, primary_key=True)
    name = Column(String(200))
    scenario_config = Column(JSONB)
    start_time = Column(DateTime, nullable=False)
    end_time = Column(DateTime, nullable=False)
    baseline_metrics = Column(JSONB)
    optimized_metrics = Column(JSONB)
    created_at = Column(DateTime, server_default=func.now())
```

---

## 3. Synthetic Data Generation

### 3.1 Zone Generation

**Strategy**: Use real city boundaries (e.g., Cluj-Napoca) and divide into logical zones.

```python
from shapely.geometry import Polygon

def generate_zones_for_city(city_center: Tuple[float, float], num_zones: int = 10) -> List[Zone]:
    """
    Generate zones using Voronoi tessellation around random points.
    
    Args:
        city_center: (lat, lon) of city center
        num_zones: Number of zones to create
    
    Returns:
        List of Zone objects
    """
    # Example for Cluj-Napoca: 46.7712, 23.6236
    zones = []
    
    # Method 1: Grid-based zones
    lat_min, lat_max = city_center[0] - 0.05, city_center[0] + 0.05
    lon_min, lon_max = city_center[1] - 0.05, city_center[1] + 0.05
    
    grid_size = int(num_zones ** 0.5)
    lat_step = (lat_max - lat_min) / grid_size
    lon_step = (lon_max - lon_min) / grid_size
    
    zone_id = 1
    for i in range(grid_size):
        for j in range(grid_size):
            polygon = Polygon([
                (lon_min + j * lon_step, lat_min + i * lat_step),
                (lon_min + (j+1) * lon_step, lat_min + i * lat_step),
                (lon_min + (j+1) * lon_step, lat_min + (i+1) * lat_step),
                (lon_min + j * lon_step, lat_min + (i+1) * lat_step),
            ])
            
            # Assign densities based on distance from center
            distance_to_center = polygon.centroid.distance(Point(city_center[1], city_center[0]))
            pop_density = max(50, 5000 - distance_to_center * 50000)
            comm_density = max(10, 1000 - distance_to_center * 10000)
            
            zones.append(Zone(
                id=zone_id,
                name=f"Zone_{i}_{j}",
                geometry=polygon,
                population_density=pop_density,
                commercial_density=comm_density,
                created_at=datetime.now()
            ))
            zone_id += 1
    
    return zones
```

---

### 3.2 Order Generation

**Strategy**: Time-varying demand with spatial clustering.

```python
import numpy as np
from scipy.stats import poisson

def generate_orders_for_day(
    zones: List[Zone],
    date: datetime.date,
    base_rate: int = 100  # orders per hour citywide
) -> List[Order]:
    """
    Generate synthetic orders with temporal and spatial patterns.
    
    Patterns:
    - Peak hours: 12-13 (lunch), 18-20 (dinner)
    - Weekend vs weekday differences
    - Zone-dependent rates (city center vs suburbs)
    """
    orders = []
    order_id = 1
    
    for hour in range(24):
        # Temporal pattern (hourly multiplier)
        if 12 <= hour <= 13:
            multiplier = 2.5  # Lunch peak
        elif 18 <= hour <= 20:
            multiplier = 3.0  # Dinner peak
        elif 7 <= hour <= 9:
            multiplier = 1.5  # Breakfast
        elif 0 <= hour <= 6:
            multiplier = 0.2  # Night
        else:
            multiplier = 1.0
        
        # Weekday/weekend
        is_weekend = date.weekday() >= 5
        if is_weekend:
            multiplier *= 1.3
        
        # Generate orders per zone
        for zone in zones:
            # Zone-specific rate (higher for city center)
            zone_multiplier = zone.commercial_density / 500  # Normalize
            expected_orders = base_rate * multiplier * zone_multiplier / len(zones)
            
            # Poisson distribution for randomness
            num_orders = poisson.rvs(expected_orders)
            
            for _ in range(num_orders):
                # Random points within zone polygon
                delivery_lat, delivery_lon = get_random_point_in_polygon(zone.geometry)
                
                # Pickup location (could be restaurant clusters)
                pickup_lat, pickup_lon = get_random_point_in_polygon(zone.geometry)
                
                order_time = datetime.combine(date, datetime.min.time()) + timedelta(hours=hour, minutes=np.random.randint(0, 60))
                
                orders.append(Order(
                    id=order_id,
                    customer_id=np.random.randint(1000, 9999),
                    pickup_location=(pickup_lat, pickup_lon),
                    delivery_location=(delivery_lat, delivery_lon),
                    zone_id=zone.id,
                    created_at=order_time,
                    scheduled_delivery_time=None,
                    actual_delivery_time=None,
                    status=OrderStatus.PENDING,
                    assigned_courier_id=None,
                    assigned_route_id=None,
                    priority=np.random.choice([0, 1, 2], p=[0.8, 0.15, 0.05])
                ))
                order_id += 1
    
    return orders

def get_random_point_in_polygon(polygon: Polygon) -> Tuple[float, float]:
    """Generate random point within polygon bounds."""
    minx, miny, maxx, maxy = polygon.bounds
    while True:
        lat = np.random.uniform(miny, maxy)
        lon = np.random.uniform(minx, maxx)
        point = Point(lon, lat)
        if polygon.contains(point):
            return lat, lon
```

---

### 3.3 Courier Generation

```python
def generate_couriers(num_couriers: int, zones: List[Zone]) -> List[Courier]:
    """Generate courier fleet with realistic distribution."""
    couriers = []
    
    vehicle_distribution = {
        VehicleType.BIKE: 0.3,
        VehicleType.SCOOTER: 0.5,
        VehicleType.CAR: 0.15,
        VehicleType.VAN: 0.05
    }
    
    for i in range(1, num_couriers + 1):
        vehicle_type = np.random.choice(
            list(vehicle_distribution.keys()),
            p=list(vehicle_distribution.values())
        )
        
        # Capacity based on vehicle
        capacity_map = {
            VehicleType.BIKE: 5,
            VehicleType.SCOOTER: 10,
            VehicleType.CAR: 15,
            VehicleType.VAN: 30
        }
        
        # Random starting location
        start_zone = np.random.choice(zones)
        start_lat, start_lon = get_random_point_in_polygon(start_zone.geometry)
        
        couriers.append(Courier(
            id=i,
            name=f"Courier_{i}",
            phone=f"+4074{np.random.randint(1000000, 9999999)}",
            vehicle_type=vehicle_type,
            max_capacity=capacity_map[vehicle_type],
            status=CourierStatus.AVAILABLE,
            current_location=(start_lat, start_lon),
            current_zone_id=start_zone.id,
            created_at=datetime.now()
        ))
    
    return couriers
```

---

## 4. Data Quality & Validation

### 4.1 Constraints

```sql
-- Ensure orders have valid locations
ALTER TABLE orders 
ADD CONSTRAINT orders_locations_check 
CHECK (ST_X(delivery_location) BETWEEN -180 AND 180 
   AND ST_Y(delivery_location) BETWEEN -90 AND 90);

-- Ensure route stops are sequential
ALTER TABLE route_stops
ADD CONSTRAINT route_stops_sequence_check
CHECK (stop_sequence > 0);

-- Ensure courier capacity is positive
ALTER TABLE couriers
ADD CONSTRAINT couriers_capacity_check
CHECK (max_capacity > 0);
```

### 4.2 Data Validation Functions

```python
def validate_order(order: Order) -> List[str]:
    """Validate order data quality."""
    errors = []
    
    if not (-90 <= order.delivery_location[0] <= 90):
        errors.append("Invalid latitude")
    
    if not (-180 <= order.delivery_location[1] <= 180):
        errors.append("Invalid longitude")
    
    if order.scheduled_delivery_time and order.scheduled_delivery_time < order.created_at:
        errors.append("Scheduled time before creation time")
    
    return errors
```

---

## 5. Data Seeding Script

```python
# backend/scripts/seed_database.py

import asyncio
from sqlalchemy.ext.asyncio import create_async_engine, AsyncSession
from sqlalchemy.orm import sessionmaker

async def seed_database():
    """Seed database with synthetic data for development."""
    engine = create_async_engine("postgresql+asyncpg://user:pass@localhost/delivery_db")
    async_session = sessionmaker(engine, class_=AsyncSession, expire_on_commit=False)
    
    async with async_session() as session:
        # 1. Generate zones
        zones = generate_zones_for_city(city_center=(46.7712, 23.6236), num_zones=10)
        for zone in zones:
            session.add(ZoneModel(**zone.__dict__))
        await session.commit()
        
        # 2. Generate couriers
        couriers = generate_couriers(num_couriers=50, zones=zones)
        for courier in couriers:
            session.add(CourierModel(**courier.__dict__))
        await session.commit()
        
        # 3. Generate historical orders (30 days)
        for days_ago in range(30, 0, -1):
            date = datetime.now().date() - timedelta(days=days_ago)
            orders = generate_orders_for_day(zones=zones, date=date)
            for order in orders:
                session.add(OrderModel(**order.__dict__))
        await session.commit()
        
        print("Database seeded successfully!")

if __name__ == "__main__":
    asyncio.run(seed_database())
```

---

## 6. Time-Series Optimization

### 6.1 TimescaleDB Extension (Optional)

```sql
-- Convert orders table to hypertable for efficient time-series queries
CREATE EXTENSION IF NOT EXISTS timescaledb;

SELECT create_hypertable('orders', 'created_at', 
                         chunk_time_interval => INTERVAL '1 day');

-- Create continuous aggregate for hourly demand
CREATE MATERIALIZED VIEW hourly_demand
WITH (timescaledb.continuous) AS
SELECT 
    time_bucket('1 hour', created_at) AS hour,
    zone_id,
    COUNT(*) as order_count
FROM orders
GROUP BY hour, zone_id;

-- Refresh policy
SELECT add_continuous_aggregate_policy('hourly_demand',
    start_offset => INTERVAL '3 hours',
    end_offset => INTERVAL '1 hour',
    schedule_interval => INTERVAL '1 hour');
```

---

## 7. Query Patterns

### 7.1 Common Queries

```python
# Get orders in zone for time window
async def get_orders_in_zone_time_window(
    session: AsyncSession,
    zone_id: int,
    start_time: datetime,
    end_time: datetime
) -> List[Order]:
    result = await session.execute(
        select(OrderModel)
        .where(OrderModel.zone_id == zone_id)
        .where(OrderModel.created_at >= start_time)
        .where(OrderModel.created_at < end_time)
    )
    return result.scalars().all()

# Get available couriers near location
async def get_available_couriers_near(
    session: AsyncSession,
    lat: float,
    lon: float,
    radius_meters: float = 5000
) -> List[Courier]:
    point = func.ST_SetSRID(func.ST_MakePoint(lon, lat), 4326)
    result = await session.execute(
        select(CourierModel)
        .where(CourierModel.status == CourierStatus.AVAILABLE)
        .where(
            func.ST_DWithin(
                CourierModel.current_location,
                point,
                radius_meters
            )
        )
    )
    return result.scalars().all()
```

---

*This data model design supports all system requirements with strong typing, validation, and efficient querying.*
