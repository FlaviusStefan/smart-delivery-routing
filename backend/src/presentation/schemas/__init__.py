"""
Pydantic schemas for API request/response validation
"""
from datetime import datetime
from typing import Optional
from pydantic import BaseModel, Field, field_validator

from src.domain.entities import CourierStatus, OrderStatus


# Zone Schemas
class ZoneBase(BaseModel):
    """Base zone schema"""
    name: str = Field(..., min_length=1, max_length=100)
    center_lat: float = Field(..., ge=-90, le=90)
    center_lon: float = Field(..., ge=-180, le=180)
    area_km2: float = Field(..., gt=0)
    population_density: int = Field(..., ge=0)


class ZoneCreate(ZoneBase):
    """Schema for creating a zone"""
    geometry: str = Field(..., description="WKT representation of zone polygon")


class ZoneUpdate(BaseModel):
    """Schema for updating a zone"""
    name: Optional[str] = Field(None, min_length=1, max_length=100)
    center_lat: Optional[float] = Field(None, ge=-90, le=90)
    center_lon: Optional[float] = Field(None, ge=-180, le=180)
    area_km2: Optional[float] = Field(None, gt=0)
    population_density: Optional[int] = Field(None, ge=0)


class ZoneResponse(ZoneBase):
    """Schema for zone response"""
    id: int
    geometry: str
    created_at: datetime
    
    model_config = {"from_attributes": True}


# Courier Schemas
class CourierBase(BaseModel):
    """Base courier schema"""
    name: str = Field(..., min_length=1, max_length=100)
    phone: str = Field(..., min_length=1, max_length=30)
    email: str = Field(..., pattern=r"^[\w\.-]+@[\w\.-]+\.\w+$")
    capacity: int = Field(..., ge=1, le=50)
    zone_id: Optional[int] = None


class CourierCreate(CourierBase):
    """Schema for creating a courier"""
    current_lat: Optional[float] = Field(None, ge=-90, le=90)
    current_lon: Optional[float] = Field(None, ge=-180, le=180)


class CourierUpdate(BaseModel):
    """Schema for updating a courier"""
    name: Optional[str] = Field(None, min_length=1, max_length=100)
    phone: Optional[str] = Field(None, min_length=1, max_length=30)
    email: Optional[str] = Field(None, pattern=r"^[\w\.-]+@[\w\.-]+\.\w+$")
    status: Optional[CourierStatus] = None
    capacity: Optional[int] = Field(None, ge=1, le=50)
    current_lat: Optional[float] = Field(None, ge=-90, le=90)
    current_lon: Optional[float] = Field(None, ge=-180, le=180)
    zone_id: Optional[int] = None


class CourierResponse(CourierBase):
    """Schema for courier response"""
    id: int
    status: CourierStatus
    current_lat: Optional[float]
    current_lon: Optional[float]
    created_at: datetime
    
    model_config = {"from_attributes": True}


# Order Schemas
class OrderBase(BaseModel):
    """Base order schema"""
    customer_name: str = Field(..., min_length=1, max_length=100)
    customer_phone: str = Field(..., min_length=1, max_length=30)
    delivery_lat: float = Field(..., ge=-90, le=90)
    delivery_lon: float = Field(..., ge=-180, le=180)
    delivery_address: str = Field(..., min_length=1)
    zone_id: int


class OrderCreate(OrderBase):
    """Schema for creating an order"""
    estimated_prep_minutes: Optional[int] = Field(None, ge=0, le=120)
    priority: int = Field(default=1, ge=1, le=5)
    notes: Optional[str] = None


class OrderUpdate(BaseModel):
    """Schema for updating an order"""
    customer_name: Optional[str] = Field(None, min_length=1, max_length=100)
    customer_phone: Optional[str] = Field(None, min_length=1, max_length=30)
    delivery_lat: Optional[float] = Field(None, ge=-90, le=90)
    delivery_lon: Optional[float] = Field(None, ge=-180, le=180)
    delivery_address: Optional[str] = Field(None, min_length=1)
    zone_id: Optional[int] = None
    status: Optional[OrderStatus] = None
    pickup_time: Optional[datetime] = None
    delivery_time: Optional[datetime] = None
    assigned_courier_id: Optional[int] = None
    estimated_prep_minutes: Optional[int] = Field(None, ge=0, le=120)
    priority: Optional[int] = Field(None, ge=1, le=5)
    notes: Optional[str] = None


class OrderResponse(OrderBase):
    """Schema for order response"""
    id: int
    status: OrderStatus
    created_at: datetime
    pickup_time: Optional[datetime]
    delivery_time: Optional[datetime]
    assigned_courier_id: Optional[int]
    estimated_prep_minutes: Optional[int]
    priority: int
    notes: Optional[str]
    
    model_config = {"from_attributes": True}


# List response schemas
class PaginatedResponse(BaseModel):
    """Base paginated response"""
    total: int
    limit: int
    offset: int


class ZoneListResponse(PaginatedResponse):
    """Paginated zone list response"""
    items: list[ZoneResponse]


class CourierListResponse(PaginatedResponse):
    """Paginated courier list response"""
    items: list[CourierResponse]


class OrderListResponse(PaginatedResponse):
    """Paginated order list response"""
    items: list[OrderResponse]
