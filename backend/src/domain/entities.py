"""
Domain entities: Core business objects

These are pure Python dataclasses with no external dependencies.
They represent the core business concepts and rules.
"""
from dataclasses import dataclass, field
from datetime import datetime
from enum import Enum
from typing import List, Optional
from decimal import Decimal


class OrderStatus(str, Enum):
    """Order lifecycle status"""
    PENDING = "pending"
    ASSIGNED = "assigned"
    IN_TRANSIT = "in_transit"
    DELIVERED = "delivered"
    CANCELLED = "cancelled"


class CourierStatus(str, Enum):
    """Courier availability status"""
    AVAILABLE = "available"
    BUSY = "busy"
    OFFLINE = "offline"
    ON_BREAK = "on_break"


class RouteStatus(str, Enum):
    """Route execution status"""
    PLANNED = "planned"
    IN_PROGRESS = "in_progress"
    COMPLETED = "completed"
    CANCELLED = "cancelled"


@dataclass(frozen=True)
class Zone:
    """Geographic delivery zone"""
    id: int
    name: str
    geometry: str  # GeoJSON polygon
    center_lat: float
    center_lon: float
    area_km2: float
    population_density: int
    created_at: datetime
    
    def __post_init__(self):
        """Validate zone data"""
        if not -90 <= self.center_lat <= 90:
            raise ValueError(f"Invalid latitude: {self.center_lat}")
        if not -180 <= self.center_lon <= 180:
            raise ValueError(f"Invalid longitude: {self.center_lon}")
        if self.area_km2 <= 0:
            raise ValueError(f"Area must be positive: {self.area_km2}")


@dataclass(frozen=True)
class Courier:
    """Delivery courier/driver"""
    id: int
    name: str
    phone: str
    email: str
    status: CourierStatus
    capacity: int
    current_lat: Optional[float]
    current_lon: Optional[float]
    zone_id: Optional[int]
    created_at: datetime
    
    def is_available(self) -> bool:
        """Check if courier can accept new orders"""
        return self.status == CourierStatus.AVAILABLE
    
    def is_active(self) -> bool:
        """Check if courier is actively working"""
        return self.status in (CourierStatus.AVAILABLE, CourierStatus.BUSY)


@dataclass(frozen=True)
class Order:
    """Customer delivery order"""
    id: int
    customer_name: str
    customer_phone: str
    delivery_lat: float
    delivery_lon: float
    delivery_address: str
    zone_id: int
    status: OrderStatus
    created_at: datetime
    pickup_time: Optional[datetime] = None
    delivery_time: Optional[datetime] = None
    assigned_courier_id: Optional[int] = None
    estimated_prep_minutes: int = 15
    priority: int = 1
    notes: Optional[str] = None
    
    def is_pending(self) -> bool:
        """Check if order is awaiting assignment"""
        return self.status == OrderStatus.PENDING
    
    def is_completed(self) -> bool:
        """Check if order has been delivered"""
        return self.status == OrderStatus.DELIVERED
    
    def delivery_duration_minutes(self) -> Optional[float]:
        """Calculate actual delivery duration"""
        if self.pickup_time and self.delivery_time:
            delta = self.delivery_time - self.pickup_time
            return delta.total_seconds() / 60
        return None


@dataclass
class RouteStop:
    """Single stop in a delivery route"""
    id: int
    route_id: int
    order_id: int
    sequence: int
    estimated_arrival: datetime
    actual_arrival: Optional[datetime] = None
    estimated_duration_minutes: int = 5
    distance_from_previous_km: float = 0.0
    
    def is_completed(self) -> bool:
        """Check if stop has been visited"""
        return self.actual_arrival is not None


@dataclass
class Route:
    """Optimized delivery route for a courier"""
    id: int
    courier_id: int
    status: RouteStatus
    created_at: datetime
    start_time: datetime
    end_time: Optional[datetime]
    total_distance_km: float
    total_duration_minutes: int
    optimization_method: str  # e.g., "greedy", "ortools", "genetic"
    stops: List[RouteStop] = field(default_factory=list)
    
    def is_active(self) -> bool:
        """Check if route is currently being executed"""
        return self.status == RouteStatus.IN_PROGRESS
    
    def is_completed(self) -> bool:
        """Check if all stops have been delivered"""
        return self.status == RouteStatus.COMPLETED
    
    def completion_percentage(self) -> float:
        """Calculate route completion percentage"""
        if not self.stops:
            return 0.0
        completed = sum(1 for stop in self.stops if stop.is_completed())
        return (completed / len(self.stops)) * 100


@dataclass(frozen=True)
class DemandPrediction:
    """ML prediction for zone demand"""
    id: int
    zone_id: int
    prediction_time: datetime
    predicted_hour: datetime
    predicted_orders: float
    confidence_lower: float
    confidence_upper: float
    model_version: str
    features: dict  # Feature values used for prediction
    created_at: datetime
    
    def is_high_demand(self, threshold: float = 10.0) -> bool:
        """Check if predicted demand is high"""
        return self.predicted_orders >= threshold
    
    def confidence_interval_width(self) -> float:
        """Calculate prediction uncertainty"""
        return self.confidence_upper - self.confidence_lower


@dataclass(frozen=True)
class CourierAllocation:
    """Proactive courier assignment to zones"""
    id: int
    courier_id: int
    zone_id: int
    allocated_at: datetime
    start_time: datetime
    end_time: datetime
    predicted_orders: float
    actual_orders: Optional[int] = None
    
    def allocation_duration_hours(self) -> float:
        """Calculate allocation duration"""
        delta = self.end_time - self.start_time
        return delta.total_seconds() / 3600
    
    def was_accurate(self, tolerance: float = 0.2) -> Optional[bool]:
        """Check if prediction was within tolerance"""
        if self.actual_orders is None:
            return None
        if self.predicted_orders == 0:
            return self.actual_orders == 0
        error = abs(self.actual_orders - self.predicted_orders) / self.predicted_orders
        return error <= tolerance
