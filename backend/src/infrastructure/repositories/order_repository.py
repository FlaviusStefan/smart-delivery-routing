"""
SQLAlchemy implementation of OrderRepository
"""
from typing import List, Optional
from datetime import datetime
from sqlalchemy import select, func
from sqlalchemy.ext.asyncio import AsyncSession

from src.domain.repositories import OrderRepository
from src.domain.entities import Order, OrderStatus
from src.infrastructure.models import OrderModel


class SQLAlchemyOrderRepository(OrderRepository):
    """Order repository using SQLAlchemy"""
    
    def __init__(self, session: AsyncSession):
        self.session = session
    
    async def get_by_id(self, order_id: int) -> Optional[Order]:
        """Get order by ID"""
        result = await self.session.execute(
            select(OrderModel).where(OrderModel.id == order_id)
        )
        model = result.scalar_one_or_none()
        return self._to_entity(model) if model else None
    
    async def list_all(
        self,
        status: Optional[OrderStatus] = None,
        zone_id: Optional[int] = None,
        courier_id: Optional[int] = None,
        from_date: Optional[datetime] = None,
        to_date: Optional[datetime] = None,
        limit: int = 100,
        offset: int = 0
    ) -> List[Order]:
        """List orders with optional filters"""
        query = select(OrderModel)
        
        if status:
            query = query.where(OrderModel.status == status.value)
        if zone_id is not None:
            query = query.where(OrderModel.zone_id == zone_id)
        if courier_id is not None:
            query = query.where(OrderModel.assigned_courier_id == courier_id)
        if from_date:
            query = query.where(OrderModel.created_at >= from_date)
        if to_date:
            query = query.where(OrderModel.created_at <= to_date)
        
        query = query.order_by(OrderModel.created_at.desc()).limit(limit).offset(offset)
        
        result = await self.session.execute(query)
        models = result.scalars().all()
        return [self._to_entity(model) for model in models]
    
    async def list_pending(self, zone_id: Optional[int] = None) -> List[Order]:
        """Get all pending orders, optionally filtered by zone"""
        query = select(OrderModel).where(
            OrderModel.status == OrderStatus.PENDING.value
        )
        
        if zone_id is not None:
            query = query.where(OrderModel.zone_id == zone_id)
        
        query = query.order_by(OrderModel.created_at.asc())
        
        result = await self.session.execute(query)
        models = result.scalars().all()
        return [self._to_entity(model) for model in models]
    
    async def create(self, order: Order) -> Order:
        """Create new order"""
        model = self._to_model(order)
        self.session.add(model)
        await self.session.flush()
        await self.session.refresh(model)
        return self._to_entity(model)
    
    async def update(self, order: Order) -> Order:
        """Update existing order"""
        result = await self.session.execute(
            select(OrderModel).where(OrderModel.id == order.id)
        )
        model = result.scalar_one()
        
        # Update fields
        model.customer_name = order.customer_name
        model.customer_phone = order.customer_phone
        model.delivery_lat = order.delivery_lat
        model.delivery_lon = order.delivery_lon
        model.delivery_address = order.delivery_address
        model.zone_id = order.zone_id
        model.status = order.status.value
        model.pickup_time = order.pickup_time
        model.delivery_time = order.delivery_time
        model.assigned_courier_id = order.assigned_courier_id
        model.estimated_prep_minutes = order.estimated_prep_minutes
        model.priority = order.priority
        model.notes = order.notes
        
        await self.session.flush()
        await self.session.refresh(model)
        return self._to_entity(model)
    
    async def delete(self, order_id: int) -> bool:
        """Delete order by ID"""
        result = await self.session.execute(
            select(OrderModel).where(OrderModel.id == order_id)
        )
        model = result.scalar_one_or_none()
        
        if model:
            await self.session.delete(model)
            await self.session.flush()
            return True
        return False
    
    async def count_by_status(self, status: OrderStatus) -> int:
        """Count orders by status"""
        result = await self.session.execute(
            select(func.count()).select_from(OrderModel).where(
                OrderModel.status == status.value
            )
        )
        return result.scalar_one()
    
    @staticmethod
    def _to_entity(model: OrderModel) -> Order:
        """Convert database model to domain entity"""
        return Order(
            id=model.id,
            customer_name=model.customer_name,
            customer_phone=model.customer_phone,
            delivery_lat=model.delivery_lat,
            delivery_lon=model.delivery_lon,
            delivery_address=model.delivery_address,
            zone_id=model.zone_id,
            status=OrderStatus(model.status),
            created_at=model.created_at,
            pickup_time=model.pickup_time,
            delivery_time=model.delivery_time,
            assigned_courier_id=model.assigned_courier_id,
            estimated_prep_minutes=model.estimated_prep_minutes,
            priority=model.priority,
            notes=model.notes,
        )
    
    @staticmethod
    def _to_model(order: Order) -> OrderModel:
        """Convert domain entity to database model"""
        return OrderModel(
            id=order.id,
            customer_name=order.customer_name,
            customer_phone=order.customer_phone,
            delivery_lat=order.delivery_lat,
            delivery_lon=order.delivery_lon,
            delivery_address=order.delivery_address,
            zone_id=order.zone_id,
            status=order.status.value,
            created_at=order.created_at,
            pickup_time=order.pickup_time,
            delivery_time=order.delivery_time,
            assigned_courier_id=order.assigned_courier_id,
            estimated_prep_minutes=order.estimated_prep_minutes,
            priority=order.priority,
            notes=order.notes,
        )
