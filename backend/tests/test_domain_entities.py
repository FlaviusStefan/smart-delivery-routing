"""
Example unit test for domain entities
"""
import pytest
from datetime import datetime

from src.domain.entities import Zone, Courier, Order, CourierStatus, OrderStatus


@pytest.mark.unit
def test_zone_validation():
    """Test zone entity validation"""
    # Valid zone
    zone = Zone(
        id=1,
        name="Centru",
        geometry="POLYGON((...))",
        center_lat=46.77,
        center_lon=23.62,
        area_km2=10.0,
        population_density=5000,
        created_at=datetime.utcnow(),
    )
    assert zone.name == "Centru"
    
    # Invalid latitude
    with pytest.raises(ValueError, match="Invalid latitude"):
        Zone(
            id=1,
            name="Invalid",
            geometry="POLYGON((...))",
            center_lat=100.0,  # Invalid
            center_lon=23.62,
            area_km2=10.0,
            population_density=5000,
            created_at=datetime.utcnow(),
        )


@pytest.mark.unit
def test_courier_is_available():
    """Test courier availability check"""
    courier = Courier(
        id=1,
        name="John Doe",
        phone="+40751234567",
        email="john@example.com",
        status=CourierStatus.AVAILABLE,
        capacity=20,
        current_lat=46.77,
        current_lon=23.62,
        zone_id=1,
        created_at=datetime.utcnow(),
    )
    
    assert courier.is_available() is True
    assert courier.is_active() is True


@pytest.mark.unit
def test_order_delivery_duration():
    """Test order delivery duration calculation"""
    now = datetime.utcnow()
    
    order = Order(
        id=1,
        customer_name="Jane Doe",
        customer_phone="+40759876543",
        delivery_lat=46.77,
        delivery_lon=23.62,
        delivery_address="Str. Memorandumului 28",
        zone_id=1,
        status=OrderStatus.DELIVERED,
        created_at=now,
        pickup_time=now,
        delivery_time=now,
    )
    
    # No duration if times are the same
    assert order.delivery_duration_minutes() == 0.0
