"""
SQLAlchemy implementation of ZoneRepository
"""
from typing import List, Optional
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession
from geoalchemy2.functions import ST_AsText

from src.domain.repositories import ZoneRepository
from src.domain.entities import Zone
from src.infrastructure.models import ZoneModel


class SQLAlchemyZoneRepository(ZoneRepository):
    """Zone repository using SQLAlchemy"""
    
    def __init__(self, session: AsyncSession):
        self.session = session
    
    async def get_by_id(self, zone_id: int) -> Optional[Zone]:
        """Get zone by ID"""
        result = await self.session.execute(
            select(ZoneModel).where(ZoneModel.id == zone_id)
        )
        model = result.scalar_one_or_none()
        return self._to_entity(model) if model else None
    
    async def get_by_name(self, name: str) -> Optional[Zone]:
        """Get zone by name"""
        result = await self.session.execute(
            select(ZoneModel).where(ZoneModel.name == name)
        )
        model = result.scalar_one_or_none()
        return self._to_entity(model) if model else None
    
    async def list_all(self) -> List[Zone]:
        """Get all zones"""
        result = await self.session.execute(select(ZoneModel))
        models = result.scalars().all()
        return [self._to_entity(model) for model in models]
    
    async def create(self, zone: Zone) -> Zone:
        """Create new zone"""
        model = self._to_model(zone)
        self.session.add(model)
        await self.session.flush()
        await self.session.refresh(model)
        return self._to_entity(model)
    
    async def update(self, zone: Zone) -> Zone:
        """Update existing zone"""
        result = await self.session.execute(
            select(ZoneModel).where(ZoneModel.id == zone.id)
        )
        model = result.scalar_one()
        
        # Update fields
        model.name = zone.name
        model.geometry = zone.geometry
        model.center_lat = zone.center_lat
        model.center_lon = zone.center_lon
        model.area_km2 = zone.area_km2
        model.population_density = zone.population_density
        
        await self.session.flush()
        await self.session.refresh(model)
        return self._to_entity(model)
    
    async def delete(self, zone_id: int) -> bool:
        """Delete zone by ID"""
        result = await self.session.execute(
            select(ZoneModel).where(ZoneModel.id == zone_id)
        )
        model = result.scalar_one_or_none()
        
        if model:
            await self.session.delete(model)
            await self.session.flush()
            return True
        return False
    
    @staticmethod
    def _to_entity(model: ZoneModel) -> Zone:
        """Convert database model to domain entity"""
        # Get WKT representation of geometry
        geometry_wkt = model.geometry
        if hasattr(model.geometry, 'desc'):
            # If it's a GeoAlchemy2 element, convert to WKT
            geometry_wkt = str(model.geometry)
        
        return Zone(
            id=model.id,
            name=model.name,
            geometry=geometry_wkt,
            center_lat=model.center_lat,
            center_lon=model.center_lon,
            area_km2=model.area_km2,
            population_density=model.population_density,
            created_at=model.created_at,
        )
    
    @staticmethod
    def _to_model(zone: Zone) -> ZoneModel:
        """Convert domain entity to database model"""
        return ZoneModel(
            id=zone.id,
            name=zone.name,
            geometry=zone.geometry,
            center_lat=zone.center_lat,
            center_lon=zone.center_lon,
            area_km2=zone.area_km2,
            population_density=zone.population_density,
            created_at=zone.created_at,
        )
