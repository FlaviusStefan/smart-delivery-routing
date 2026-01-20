"""
Repository interfaces for domain entities

Following the Repository pattern to abstract data access layer.
All repositories use async/await for non-blocking database operations.
"""
from abc import ABC, abstractmethod
from typing import List, Optional
from datetime import datetime

from src.domain.entities import Zone, Courier, Order, CourierStatus, OrderStatus


class ZoneRepository(ABC):
    """Abstract repository for Zone aggregate"""
    
    @abstractmethod
    async def get_by_id(self, zone_id: int) -> Optional[Zone]:
        """Get zone by ID"""
        pass
    
    @abstractmethod
    async def get_by_name(self, name: str) -> Optional[Zone]:
        """Get zone by name"""
        pass
    
    @abstractmethod
    async def list_all(self) -> List[Zone]:
        """Get all zones"""
        pass
    
    @abstractmethod
    async def create(self, zone: Zone) -> Zone:
        """Create new zone"""
        pass
    
    @abstractmethod
    async def update(self, zone: Zone) -> Zone:
        """Update existing zone"""
        pass
    
    @abstractmethod
    async def delete(self, zone_id: int) -> bool:
        """Delete zone by ID"""
        pass


class CourierRepository(ABC):
    """Abstract repository for Courier aggregate"""
    
    @abstractmethod
    async def get_by_id(self, courier_id: int) -> Optional[Courier]:
        """Get courier by ID"""
        pass
    
    @abstractmethod
    async def get_by_phone(self, phone: str) -> Optional[Courier]:
        """Get courier by phone number"""
        pass
    
    @abstractmethod
    async def list_all(
        self,
        status: Optional[CourierStatus] = None,
        zone_id: Optional[int] = None,
        limit: int = 100,
        offset: int = 0
    ) -> List[Courier]:
        """List couriers with optional filters"""
        pass
    
    @abstractmethod
    async def list_available(self, zone_id: Optional[int] = None) -> List[Courier]:
        """Get all available couriers, optionally filtered by zone"""
        pass
    
    @abstractmethod
    async def create(self, courier: Courier) -> Courier:
        """Create new courier"""
        pass
    
    @abstractmethod
    async def update(self, courier: Courier) -> Courier:
        """Update existing courier"""
        pass
    
    @abstractmethod
    async def delete(self, courier_id: int) -> bool:
        """Delete courier by ID"""
        pass


class OrderRepository(ABC):
    """Abstract repository for Order aggregate"""
    
    @abstractmethod
    async def get_by_id(self, order_id: int) -> Optional[Order]:
        """Get order by ID"""
        pass
    
    @abstractmethod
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
        pass
    
    @abstractmethod
    async def list_pending(self, zone_id: Optional[int] = None) -> List[Order]:
        """Get all pending orders, optionally filtered by zone"""
        pass
    
    @abstractmethod
    async def create(self, order: Order) -> Order:
        """Create new order"""
        pass
    
    @abstractmethod
    async def update(self, order: Order) -> Order:
        """Update existing order"""
        pass
    
    @abstractmethod
    async def delete(self, order_id: int) -> bool:
        """Delete order by ID"""
        pass
    
    @abstractmethod
    async def count_by_status(self, status: OrderStatus) -> int:
        """Count orders by status"""
        pass
