"""
Pytest configuration and fixtures

Provides reusable test fixtures for database, API client, and test data.
"""
import asyncio
from typing import AsyncGenerator, Generator

import pytest
import pytest_asyncio
from faker import Faker
from httpx import AsyncClient
from sqlalchemy.ext.asyncio import AsyncSession, create_async_engine
from sqlalchemy.orm import sessionmaker
from sqlalchemy.pool import NullPool

from src.config import settings
from src.infrastructure.database import Base, get_db
from src.main import app

# Test database URL (use separate database for testing)
TEST_DATABASE_URL = settings.database_url.replace("/smart_delivery", "/smart_delivery_test")

fake = Faker()


@pytest.fixture(scope="session")
def event_loop() -> Generator:
    """Create an instance of the default event loop for the test session."""
    loop = asyncio.get_event_loop_policy().new_event_loop()
    yield loop
    loop.close()


@pytest_asyncio.fixture(scope="function")
async def test_engine():
    """Create a test database engine"""
    engine = create_async_engine(
        TEST_DATABASE_URL,
        poolclass=NullPool,  # No connection pooling for tests
        echo=False,
    )
    
    # Create all tables
    async with engine.begin() as conn:
        await conn.run_sync(Base.metadata.create_all)
    
    yield engine
    
    # Drop all tables after test
    async with engine.begin() as conn:
        await conn.run_sync(Base.metadata.drop_all)
    
    await engine.dispose()


@pytest_asyncio.fixture(scope="function")
async def db_session(test_engine) -> AsyncGenerator[AsyncSession, None]:
    """
    Provide a database session for testing
    
    Each test gets a fresh session that's rolled back after the test.
    """
    async_session = sessionmaker(
        test_engine,
        class_=AsyncSession,
        expire_on_commit=False,
        autocommit=False,
        autoflush=False,
    )
    
    async with async_session() as session:
        try:
            yield session
            await session.commit()
        except Exception:
            await session.rollback()
            raise
        finally:
            await session.close()


@pytest_asyncio.fixture(scope="function")
async def client(db_session: AsyncSession) -> AsyncGenerator[AsyncClient, None]:
    """
    Provide an HTTP client for testing FastAPI endpoints
    
    Overrides the database dependency to use the test database.
    """
    async def override_get_db():
        yield db_session
    
    app.dependency_overrides[get_db] = override_get_db
    
    async with AsyncClient(app=app, base_url="http://test") as test_client:
        yield test_client
    
    app.dependency_overrides.clear()


# Test data factories
@pytest.fixture
def zone_factory(db_session: AsyncSession):
    """Factory for creating test zones"""
    from src.infrastructure.models import ZoneModel
    
    async def create_zone(**kwargs):
        zone_data = {
            "name": fake.city(),
            "geometry": "SRID=4326;POLYGON((23.5 46.7, 23.6 46.7, 23.6 46.8, 23.5 46.8, 23.5 46.7))",
            "center_lat": 46.75,
            "center_lon": 23.55,
            "area_km2": 10.0,
            "population_density": 5000,
        }
        zone_data.update(kwargs)
        
        zone = ZoneModel(**zone_data)
        db_session.add(zone)
        await db_session.commit()
        await db_session.refresh(zone)
        return zone
    
    return create_zone


@pytest.fixture
def courier_factory(db_session: AsyncSession):
    """Factory for creating test couriers"""
    from src.domain.entities import CourierStatus
    from src.infrastructure.models import CourierModel
    
    async def create_courier(**kwargs):
        courier_data = {
            "name": fake.name(),
            "phone": fake.phone_number(),
            "email": fake.email(),
            "status": CourierStatus.AVAILABLE,
            "capacity": 20,
            "current_lat": 46.77,
            "current_lon": 23.62,
        }
        courier_data.update(kwargs)
        
        courier = CourierModel(**courier_data)
        db_session.add(courier)
        await db_session.commit()
        await db_session.refresh(courier)
        return courier
    
    return create_courier


@pytest.fixture
def order_factory(db_session: AsyncSession):
    """Factory for creating test orders"""
    from src.domain.entities import OrderStatus
    from src.infrastructure.models import OrderModel
    
    async def create_order(**kwargs):
        order_data = {
            "customer_name": fake.name(),
            "customer_phone": fake.phone_number(),
            "delivery_lat": 46.77,
            "delivery_lon": 23.62,
            "delivery_address": fake.address(),
            "status": OrderStatus.PENDING,
        }
        order_data.update(kwargs)
        
        order = OrderModel(**order_data)
        db_session.add(order)
        await db_session.commit()
        await db_session.refresh(order)
        return order
    
    return create_order


# Markers for categorizing tests
pytest.mark.unit = pytest.mark.unit
pytest.mark.integration = pytest.mark.integration
pytest.mark.slow = pytest.mark.slow
pytest.mark.ml = pytest.mark.ml
pytest.mark.routing = pytest.mark.routing
pytest.mark.simulation = pytest.mark.simulation
