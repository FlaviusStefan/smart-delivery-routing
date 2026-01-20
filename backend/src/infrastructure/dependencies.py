"""
Dependency injection for FastAPI
"""
from typing import AsyncGenerator
from sqlalchemy.ext.asyncio import AsyncSession

from src.infrastructure.database import get_db_context
from src.infrastructure.repositories import (
    SQLAlchemyZoneRepository,
    SQLAlchemyCourierRepository,
    SQLAlchemyOrderRepository
)
from src.domain.repositories import ZoneRepository, CourierRepository, OrderRepository


async def get_db() -> AsyncGenerator[AsyncSession, None]:
    """Get database session"""
    async with get_db_context() as session:
        yield session


async def get_zone_repository(session: AsyncSession = None) -> ZoneRepository:
    """Get zone repository"""
    if session is None:
        async with get_db_context() as session:
            return SQLAlchemyZoneRepository(session)
    return SQLAlchemyZoneRepository(session)


async def get_courier_repository(session: AsyncSession = None) -> CourierRepository:
    """Get courier repository"""
    if session is None:
        async with get_db_context() as session:
            return SQLAlchemyCourierRepository(session)
    return SQLAlchemyCourierRepository(session)


async def get_order_repository(session: AsyncSession = None) -> OrderRepository:
    """Get order repository"""
    if session is None:
        async with get_db_context() as session:
            return SQLAlchemyOrderRepository(session)
    return SQLAlchemyOrderRepository(session)
