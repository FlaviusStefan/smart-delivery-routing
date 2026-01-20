"""
Zone API endpoints
"""
from typing import List, Optional
from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy.ext.asyncio import AsyncSession

from src.infrastructure.dependencies import get_db
from src.infrastructure.repositories import SQLAlchemyZoneRepository
from src.presentation.schemas import (
    ZoneCreate,
    ZoneUpdate,
    ZoneResponse,
    ZoneListResponse
)

router = APIRouter(prefix="/zones", tags=["zones"])


@router.get("/", response_model=ZoneListResponse)
async def list_zones(
    limit: int = Query(default=100, ge=1, le=1000),
    offset: int = Query(default=0, ge=0),
    session: AsyncSession = Depends(get_db)
):
    """List all zones with pagination"""
    repo = SQLAlchemyZoneRepository(session)
    zones = await repo.list_all()
    
    # Apply pagination
    paginated_zones = zones[offset:offset + limit]
    
    return ZoneListResponse(
        total=len(zones),
        limit=limit,
        offset=offset,
        items=[ZoneResponse.model_validate(zone) for zone in paginated_zones]
    )


@router.get("/{zone_id}", response_model=ZoneResponse)
async def get_zone(
    zone_id: int,
    session: AsyncSession = Depends(get_db)
):
    """Get a zone by ID"""
    repo = SQLAlchemyZoneRepository(session)
    zone = await repo.get_by_id(zone_id)
    
    if not zone:
        raise HTTPException(status_code=404, detail="Zone not found")
    
    return ZoneResponse.model_validate(zone)


@router.post("/", response_model=ZoneResponse, status_code=201)
async def create_zone(
    zone_data: ZoneCreate,
    session: AsyncSession = Depends(get_db)
):
    """Create a new zone"""
    from src.domain.entities import Zone
    
    repo = SQLAlchemyZoneRepository(session)
    
    # Check if zone with same name exists
    existing_zone = await repo.get_by_name(zone_data.name)
    if existing_zone:
        raise HTTPException(status_code=409, detail="Zone with this name already exists")
    
    # Create zone entity
    zone = Zone(
        name=zone_data.name,
        geometry=zone_data.geometry,
        center_lat=zone_data.center_lat,
        center_lon=zone_data.center_lon,
        area_km2=zone_data.area_km2,
        population_density=zone_data.population_density
    )
    
    created_zone = await repo.create(zone)
    return ZoneResponse.model_validate(created_zone)


@router.put("/{zone_id}", response_model=ZoneResponse)
async def update_zone(
    zone_id: int,
    zone_data: ZoneUpdate,
    session: AsyncSession = Depends(get_db)
):
    """Update a zone"""
    repo = SQLAlchemyZoneRepository(session)
    
    # Check if zone exists
    zone = await repo.get_by_id(zone_id)
    if not zone:
        raise HTTPException(status_code=404, detail="Zone not found")
    
    # Update fields
    update_data = zone_data.model_dump(exclude_unset=True)
    for field, value in update_data.items():
        setattr(zone, field, value)
    
    updated_zone = await repo.update(zone)
    return ZoneResponse.model_validate(updated_zone)


@router.delete("/{zone_id}", status_code=204)
async def delete_zone(
    zone_id: int,
    session: AsyncSession = Depends(get_db)
):
    """Delete a zone"""
    repo = SQLAlchemyZoneRepository(session)
    
    # Check if zone exists
    zone = await repo.get_by_id(zone_id)
    if not zone:
        raise HTTPException(status_code=404, detail="Zone not found")
    
    await repo.delete(zone_id)
