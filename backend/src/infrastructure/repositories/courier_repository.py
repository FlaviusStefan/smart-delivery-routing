"""
SQLAlchemy implementation of CourierRepository
"""
from typing import List, Optional
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from src.domain.repositories import CourierRepository
from src.domain.entities import Courier, CourierStatus
from src.infrastructure.models import CourierModel


class SQLAlchemyCourierRepository(CourierRepository):
    """Courier repository using SQLAlchemy"""
    
    def __init__(self, session: AsyncSession):
        self.session = session
    
    async def get_by_id(self, courier_id: int) -> Optional[Courier]:
        """Get courier by ID"""
        result = await self.session.execute(
            select(CourierModel).where(CourierModel.id == courier_id)
        )
        model = result.scalar_one_or_none()
        return self._to_entity(model) if model else None
    
    async def get_by_phone(self, phone: str) -> Optional[Courier]:
        """Get courier by phone number"""
        result = await self.session.execute(
            select(CourierModel).where(CourierModel.phone == phone)
        )
        model = result.scalar_one_or_none()
        return self._to_entity(model) if model else None
    
    async def list_all(
        self,
        status: Optional[CourierStatus] = None,
        zone_id: Optional[int] = None,
        limit: int = 100,
        offset: int = 0
    ) -> List[Courier]:
        """List couriers with optional filters"""
        query = select(CourierModel)
        
        if status:
            query = query.where(CourierModel.status == status.value)
        if zone_id is not None:
            query = query.where(CourierModel.zone_id == zone_id)
        
        query = query.limit(limit).offset(offset)
        
        result = await self.session.execute(query)
        models = result.scalars().all()
        return [self._to_entity(model) for model in models]
    
    async def list_available(self, zone_id: Optional[int] = None) -> List[Courier]:
        """Get all available couriers, optionally filtered by zone"""
        query = select(CourierModel).where(
            CourierModel.status == CourierStatus.AVAILABLE.value
        )
        
        if zone_id is not None:
            query = query.where(CourierModel.zone_id == zone_id)
        
        result = await self.session.execute(query)
        models = result.scalars().all()
        return [self._to_entity(model) for model in models]
    
    async def create(self, courier: Courier) -> Courier:
        """Create new courier"""
        model = self._to_model(courier)
        self.session.add(model)
        await self.session.flush()
        await self.session.refresh(model)
        return self._to_entity(model)
    
    async def update(self, courier: Courier) -> Courier:
        """Update existing courier"""
        result = await self.session.execute(
            select(CourierModel).where(CourierModel.id == courier.id)
        )
        model = result.scalar_one()
        
        # Update fields
        model.name = courier.name
        model.phone = courier.phone
        model.email = courier.email
        model.status = courier.status.value
        model.capacity = courier.capacity
        model.current_lat = courier.current_lat
        model.current_lon = courier.current_lon
        model.zone_id = courier.zone_id
        
        await self.session.flush()
        await self.session.refresh(model)
        return self._to_entity(model)
    
    async def delete(self, courier_id: int) -> bool:
        """Delete courier by ID"""
        result = await self.session.execute(
            select(CourierModel).where(CourierModel.id == courier_id)
        )
        model = result.scalar_one_or_none()
        
        if model:
            await self.session.delete(model)
            await self.session.flush()
            return True
        return False
    
    @staticmethod
    def _to_entity(model: CourierModel) -> Courier:
        """Convert database model to domain entity"""
        return Courier(
            id=model.id,
            name=model.name,
            phone=model.phone,
            email=model.email,
            status=CourierStatus(model.status),
            capacity=model.capacity,
            current_lat=model.current_lat,
            current_lon=model.current_lon,
            zone_id=model.zone_id,
            created_at=model.created_at,
        )
    
    @staticmethod
    def _to_model(courier: Courier) -> CourierModel:
        """Convert domain entity to database model"""
        return CourierModel(
            id=courier.id,
            name=courier.name,
            phone=courier.phone,
            email=courier.email,
            status=courier.status.value,
            capacity=courier.capacity,
            current_lat=courier.current_lat,
            current_lon=courier.current_lon,
            zone_id=courier.zone_id,
            created_at=courier.created_at,
        )
