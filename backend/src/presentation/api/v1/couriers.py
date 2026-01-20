"""
Courier API endpoints
"""
from typing import List, Optional
from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy.ext.asyncio import AsyncSession

from src.domain.entities import CourierStatus
from src.infrastructure.dependencies import get_db
from src.infrastructure.repositories import SQLAlchemyCourierRepository
from src.presentation.schemas import (
    CourierCreate,
    CourierUpdate,
    CourierResponse,
    CourierListResponse
)

router = APIRouter(prefix="/couriers", tags=["couriers"])


@router.get("/", response_model=CourierListResponse)
async def list_couriers(
    status: Optional[CourierStatus] = Query(default=None),
    zone_id: Optional[int] = Query(default=None),
    limit: int = Query(default=100, ge=1, le=1000),
    offset: int = Query(default=0, ge=0),
    session: AsyncSession = Depends(get_db)
):
    """List couriers with optional filtering"""
    repo = SQLAlchemyCourierRepository(session)
    couriers = await repo.list_all(
        status=status,
        zone_id=zone_id,
        limit=limit,
        offset=offset
    )
    
    # Get total count (simplified - would need separate count query in production)
    all_couriers = await repo.list_all()
    total = len(all_couriers)
    
    return CourierListResponse(
        total=total,
        limit=limit,
        offset=offset,
        items=[CourierResponse.model_validate(c) for c in couriers]
    )


@router.get("/available", response_model=list[CourierResponse])
async def list_available_couriers(
    session: AsyncSession = Depends(get_db)
):
    """List all available couriers"""
    repo = SQLAlchemyCourierRepository(session)
    couriers = await repo.list_available()
    return [CourierResponse.model_validate(c) for c in couriers]


@router.get("/{courier_id}", response_model=CourierResponse)
async def get_courier(
    courier_id: int,
    session: AsyncSession = Depends(get_db)
):
    """Get a courier by ID"""
    repo = SQLAlchemyCourierRepository(session)
    courier = await repo.get_by_id(courier_id)
    
    if not courier:
        raise HTTPException(status_code=404, detail="Courier not found")
    
    return CourierResponse.model_validate(courier)


@router.post("/", response_model=CourierResponse, status_code=201)
async def create_courier(
    courier_data: CourierCreate,
    session: AsyncSession = Depends(get_db)
):
    """Create a new courier"""
    from src.domain.entities import Courier
    
    repo = SQLAlchemyCourierRepository(session)
    
    # Check if courier with same phone exists
    existing_courier = await repo.get_by_phone(courier_data.phone)
    if existing_courier:
        raise HTTPException(status_code=409, detail="Courier with this phone already exists")
    
    # Create courier entity
    courier = Courier(
        name=courier_data.name,
        phone=courier_data.phone,
        email=courier_data.email,
        status=CourierStatus.AVAILABLE,
        capacity=courier_data.capacity,
        current_lat=courier_data.current_lat,
        current_lon=courier_data.current_lon,
        zone_id=courier_data.zone_id
    )
    
    created_courier = await repo.create(courier)
    return CourierResponse.model_validate(created_courier)


@router.put("/{courier_id}", response_model=CourierResponse)
async def update_courier(
    courier_id: int,
    courier_data: CourierUpdate,
    session: AsyncSession = Depends(get_db)
):
    """Update a courier"""
    repo = SQLAlchemyCourierRepository(session)
    
    # Check if courier exists
    courier = await repo.get_by_id(courier_id)
    if not courier:
        raise HTTPException(status_code=404, detail="Courier not found")
    
    # Update fields
    update_data = courier_data.model_dump(exclude_unset=True)
    for field, value in update_data.items():
        setattr(courier, field, value)
    
    updated_courier = await repo.update(courier)
    return CourierResponse.model_validate(updated_courier)


@router.delete("/{courier_id}", status_code=204)
async def delete_courier(
    courier_id: int,
    session: AsyncSession = Depends(get_db)
):
    """Delete a courier"""
    repo = SQLAlchemyCourierRepository(session)
    
    # Check if courier exists
    courier = await repo.get_by_id(courier_id)
    if not courier:
        raise HTTPException(status_code=404, detail="Courier not found")
    
    await repo.delete(courier_id)
