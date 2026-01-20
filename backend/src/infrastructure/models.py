"""
SQLAlchemy ORM models for database tables

These models map to PostgreSQL tables and include PostGIS geometry types.
They follow the schema defined in docs/02-DATA-MODELS.md
"""
from datetime import datetime
from typing import Optional

from geoalchemy2 import Geometry
from sqlalchemy import (
    TIMESTAMP,
    Boolean,
    CheckConstraint,
    Enum,
    Float,
    ForeignKey,
    Index,
    Integer,
    JSON,
    String,
    Text,
)
from sqlalchemy.orm import Mapped, mapped_column, relationship

from src.domain.entities import CourierStatus, OrderStatus, RouteStatus
from src.infrastructure.database import Base


class ZoneModel(Base):
    """Geographic delivery zones"""
    __tablename__ = "zones"
    
    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    name: Mapped[str] = mapped_column(String(100), nullable=False, unique=True)
    geometry: Mapped[str] = mapped_column(Geometry("POLYGON", srid=4326), nullable=False)
    center_lat: Mapped[float] = mapped_column(Float, nullable=False)
    center_lon: Mapped[float] = mapped_column(Float, nullable=False)
    area_km2: Mapped[float] = mapped_column(Float, nullable=False)
    population_density: Mapped[int] = mapped_column(Integer, nullable=False, default=0)
    created_at: Mapped[datetime] = mapped_column(
        TIMESTAMP(timezone=True),
        nullable=False,
        default=datetime.utcnow
    )
    
    # Relationships
    orders: Mapped[list["OrderModel"]] = relationship("OrderModel", back_populates="zone")
    couriers: Mapped[list["CourierModel"]] = relationship("CourierModel", back_populates="zone")
    predictions: Mapped[list["DemandPredictionModel"]] = relationship(
        "DemandPredictionModel", back_populates="zone"
    )
    
    # Indexes
    __table_args__ = (
        CheckConstraint("center_lat >= -90 AND center_lat <= 90", name="check_lat_range"),
        CheckConstraint("center_lon >= -180 AND center_lon <= 180", name="check_lon_range"),
        CheckConstraint("area_km2 > 0", name="check_positive_area"),
    )


class CourierModel(Base):
    """Delivery couriers/drivers"""
    __tablename__ = "couriers"
    
    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    name: Mapped[str] = mapped_column(String(100), nullable=False)
    phone: Mapped[str] = mapped_column(String(30), nullable=False, unique=True)
    email: Mapped[str] = mapped_column(String(100), nullable=False, unique=True)
    status: Mapped[str] = mapped_column(
        Enum(CourierStatus, native_enum=False),
        nullable=False,
        default=CourierStatus.OFFLINE
    )
    capacity: Mapped[int] = mapped_column(Integer, nullable=False, default=20)
    current_lat: Mapped[Optional[float]] = mapped_column(Float, nullable=True)
    current_lon: Mapped[Optional[float]] = mapped_column(Float, nullable=True)
    zone_id: Mapped[Optional[int]] = mapped_column(
        Integer,
        ForeignKey("zones.id", ondelete="SET NULL"),
        nullable=True
    )
    created_at: Mapped[datetime] = mapped_column(
        TIMESTAMP(timezone=True),
        nullable=False,
        default=datetime.utcnow
    )
    
    # Relationships
    zone: Mapped[Optional["ZoneModel"]] = relationship("ZoneModel", back_populates="couriers")
    orders: Mapped[list["OrderModel"]] = relationship("OrderModel", back_populates="courier")
    routes: Mapped[list["RouteModel"]] = relationship("RouteModel", back_populates="courier")
    
    # Indexes
    __table_args__ = (
        Index("idx_couriers_status", "status"),
        Index("idx_couriers_zone", "zone_id"),
        CheckConstraint("capacity > 0 AND capacity <= 100", name="check_capacity_range"),
    )


class OrderModel(Base):
    """Customer delivery orders"""
    __tablename__ = "orders"
    
    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    customer_name: Mapped[str] = mapped_column(String(100), nullable=False)
    customer_phone: Mapped[str] = mapped_column(String(30), nullable=False)
    delivery_lat: Mapped[float] = mapped_column(Float, nullable=False)
    delivery_lon: Mapped[float] = mapped_column(Float, nullable=False)
    delivery_address: Mapped[str] = mapped_column(Text, nullable=False)
    zone_id: Mapped[int] = mapped_column(
        Integer,
        ForeignKey("zones.id", ondelete="CASCADE"),
        nullable=False
    )
    status: Mapped[str] = mapped_column(
        Enum(OrderStatus, native_enum=False),
        nullable=False,
        default=OrderStatus.PENDING
    )
    created_at: Mapped[datetime] = mapped_column(
        TIMESTAMP(timezone=True),
        nullable=False,
        default=datetime.utcnow
    )
    pickup_time: Mapped[Optional[datetime]] = mapped_column(
        TIMESTAMP(timezone=True),
        nullable=True
    )
    delivery_time: Mapped[Optional[datetime]] = mapped_column(
        TIMESTAMP(timezone=True),
        nullable=True
    )
    assigned_courier_id: Mapped[Optional[int]] = mapped_column(
        Integer,
        ForeignKey("couriers.id", ondelete="SET NULL"),
        nullable=True
    )
    estimated_prep_minutes: Mapped[int] = mapped_column(Integer, nullable=False, default=15)
    priority: Mapped[int] = mapped_column(Integer, nullable=False, default=1)
    notes: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    
    # Relationships
    zone: Mapped["ZoneModel"] = relationship("ZoneModel", back_populates="orders")
    courier: Mapped[Optional["CourierModel"]] = relationship(
        "CourierModel", back_populates="orders"
    )
    route_stops: Mapped[list["RouteStopModel"]] = relationship(
        "RouteStopModel", back_populates="order"
    )
    
    # Indexes
    __table_args__ = (
        Index("idx_orders_status", "status"),
        Index("idx_orders_zone", "zone_id"),
        Index("idx_orders_courier", "assigned_courier_id"),
        Index("idx_orders_created_at", "created_at"),
        CheckConstraint("delivery_lat >= -90 AND delivery_lat <= 90", name="check_order_lat"),
        CheckConstraint("delivery_lon >= -180 AND delivery_lon <= 180", name="check_order_lon"),
        CheckConstraint("priority >= 1 AND priority <= 10", name="check_priority_range"),
    )


class RouteModel(Base):
    """Optimized delivery routes"""
    __tablename__ = "routes"
    
    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    courier_id: Mapped[int] = mapped_column(
        Integer,
        ForeignKey("couriers.id", ondelete="CASCADE"),
        nullable=False
    )
    status: Mapped[str] = mapped_column(
        Enum(RouteStatus, native_enum=False),
        nullable=False,
        default=RouteStatus.PLANNED
    )
    created_at: Mapped[datetime] = mapped_column(
        TIMESTAMP(timezone=True),
        nullable=False,
        default=datetime.utcnow
    )
    start_time: Mapped[datetime] = mapped_column(TIMESTAMP(timezone=True), nullable=False)
    end_time: Mapped[Optional[datetime]] = mapped_column(
        TIMESTAMP(timezone=True),
        nullable=True
    )
    total_distance_km: Mapped[float] = mapped_column(Float, nullable=False, default=0.0)
    total_duration_minutes: Mapped[int] = mapped_column(Integer, nullable=False, default=0)
    optimization_method: Mapped[str] = mapped_column(String(50), nullable=False)
    
    # Relationships
    courier: Mapped["CourierModel"] = relationship("CourierModel", back_populates="routes")
    stops: Mapped[list["RouteStopModel"]] = relationship(
        "RouteStopModel",
        back_populates="route",
        order_by="RouteStopModel.sequence"
    )
    
    # Indexes
    __table_args__ = (
        Index("idx_routes_courier", "courier_id"),
        Index("idx_routes_status", "status"),
        Index("idx_routes_start_time", "start_time"),
        CheckConstraint("total_distance_km >= 0", name="check_positive_distance"),
        CheckConstraint("total_duration_minutes >= 0", name="check_positive_duration"),
    )


class RouteStopModel(Base):
    """Individual stops in a delivery route"""
    __tablename__ = "route_stops"
    
    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    route_id: Mapped[int] = mapped_column(
        Integer,
        ForeignKey("routes.id", ondelete="CASCADE"),
        nullable=False
    )
    order_id: Mapped[int] = mapped_column(
        Integer,
        ForeignKey("orders.id", ondelete="CASCADE"),
        nullable=False
    )
    sequence: Mapped[int] = mapped_column(Integer, nullable=False)
    estimated_arrival: Mapped[datetime] = mapped_column(
        TIMESTAMP(timezone=True),
        nullable=False
    )
    actual_arrival: Mapped[Optional[datetime]] = mapped_column(
        TIMESTAMP(timezone=True),
        nullable=True
    )
    estimated_duration_minutes: Mapped[int] = mapped_column(Integer, nullable=False, default=5)
    distance_from_previous_km: Mapped[float] = mapped_column(Float, nullable=False, default=0.0)
    
    # Relationships
    route: Mapped["RouteModel"] = relationship("RouteModel", back_populates="stops")
    order: Mapped["OrderModel"] = relationship("OrderModel", back_populates="route_stops")
    
    # Indexes
    __table_args__ = (
        Index("idx_route_stops_route", "route_id"),
        Index("idx_route_stops_order", "order_id"),
        Index("idx_route_stops_sequence", "route_id", "sequence"),
        CheckConstraint("sequence >= 0", name="check_positive_sequence"),
        CheckConstraint("estimated_duration_minutes > 0", name="check_positive_stop_duration"),
    )


class DemandPredictionModel(Base):
    """ML demand predictions for zones"""
    __tablename__ = "demand_predictions"
    
    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    zone_id: Mapped[int] = mapped_column(
        Integer,
        ForeignKey("zones.id", ondelete="CASCADE"),
        nullable=False
    )
    prediction_time: Mapped[datetime] = mapped_column(
        TIMESTAMP(timezone=True),
        nullable=False,
        default=datetime.utcnow
    )
    predicted_hour: Mapped[datetime] = mapped_column(TIMESTAMP(timezone=True), nullable=False)
    predicted_orders: Mapped[float] = mapped_column(Float, nullable=False)
    confidence_lower: Mapped[float] = mapped_column(Float, nullable=False)
    confidence_upper: Mapped[float] = mapped_column(Float, nullable=False)
    model_version: Mapped[str] = mapped_column(String(50), nullable=False)
    features: Mapped[dict] = mapped_column(JSON, nullable=False)
    created_at: Mapped[datetime] = mapped_column(
        TIMESTAMP(timezone=True),
        nullable=False,
        default=datetime.utcnow
    )
    
    # Relationships
    zone: Mapped["ZoneModel"] = relationship("ZoneModel", back_populates="predictions")
    
    # Indexes
    __table_args__ = (
        Index("idx_predictions_zone", "zone_id"),
        Index("idx_predictions_predicted_hour", "predicted_hour"),
        Index("idx_predictions_zone_hour", "zone_id", "predicted_hour"),
        CheckConstraint("predicted_orders >= 0", name="check_nonnegative_prediction"),
        CheckConstraint(
            "confidence_lower <= predicted_orders AND predicted_orders <= confidence_upper",
            name="check_confidence_bounds"
        ),
    )


class CourierAllocationModel(Base):
    """Proactive courier allocations to zones"""
    __tablename__ = "courier_allocations"
    
    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    courier_id: Mapped[int] = mapped_column(
        Integer,
        ForeignKey("couriers.id", ondelete="CASCADE"),
        nullable=False
    )
    zone_id: Mapped[int] = mapped_column(
        Integer,
        ForeignKey("zones.id", ondelete="CASCADE"),
        nullable=False
    )
    allocated_at: Mapped[datetime] = mapped_column(
        TIMESTAMP(timezone=True),
        nullable=False,
        default=datetime.utcnow
    )
    start_time: Mapped[datetime] = mapped_column(TIMESTAMP(timezone=True), nullable=False)
    end_time: Mapped[datetime] = mapped_column(TIMESTAMP(timezone=True), nullable=False)
    predicted_orders: Mapped[float] = mapped_column(Float, nullable=False)
    actual_orders: Mapped[Optional[int]] = mapped_column(Integer, nullable=True)
    
    # Indexes
    __table_args__ = (
        Index("idx_allocations_courier", "courier_id"),
        Index("idx_allocations_zone", "zone_id"),
        Index("idx_allocations_start_time", "start_time"),
        CheckConstraint("end_time > start_time", name="check_valid_time_range"),
        CheckConstraint("predicted_orders >= 0", name="check_nonnegative_predicted"),
    )
