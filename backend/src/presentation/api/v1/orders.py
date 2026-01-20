"""
Order API endpoints
"""
from typing import List, Optional
from datetime import datetime
from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy.ext.asyncio import AsyncSession

from src.domain.entities import OrderStatus
from src.infrastructure.dependencies import get_db
from src.infrastructure.repositories import SQLAlchemyOrderRepository
from src.presentation.schemas import (
    OrderCreate,
    OrderUpdate,
    OrderResponse,
    OrderListResponse
)

router = APIRouter(prefix="/orders", tags=["orders"])


@router.get("/", response_model=OrderListResponse)
async def list_orders(
    status: Optional[OrderStatus] = Query(default=None),
    zone_id: Optional[int] = Query(default=None),
    courier_id: Optional[int] = Query(default=None),
    from_date: Optional[datetime] = Query(default=None),
    to_date: Optional[datetime] = Query(default=None),
    limit: int = Query(default=100, ge=1, le=1000),
    offset: int = Query(default=0, ge=0),
    session: AsyncSession = Depends(get_db)
):
    """List orders with optional filtering"""
    repo = SQLAlchemyOrderRepository(session)
    orders = await repo.list_all(
        status=status,
        zone_id=zone_id,
        courier_id=courier_id,
        from_date=from_date,
        to_date=to_date,
        limit=limit,
        offset=offset
    )
    
    # Get total count (simplified)
    all_orders = await repo.list_all()
    total = len(all_orders)
    
    return OrderListResponse(
        total=total,
        limit=limit,
        offset=offset,
        items=[OrderResponse.model_validate(o) for o in orders]
    )


@router.get("/pending", response_model=list[OrderResponse])
async def list_pending_orders(
    session: AsyncSession = Depends(get_db)
):
    """List all pending orders"""
    repo = SQLAlchemyOrderRepository(session)
    orders = await repo.list_pending()
    return [OrderResponse.model_validate(o) for o in orders]


@router.get("/stats", response_model=dict)
async def get_order_stats(
    session: AsyncSession = Depends(get_db)
):
    """Get order statistics by status"""
    repo = SQLAlchemyOrderRepository(session)
    
    stats = {}
    for status in OrderStatus:
        count = await repo.count_by_status(status)
        stats[status.value] = count
    
    return stats


@router.get("/{order_id}", response_model=OrderResponse)
async def get_order(
    order_id: int,
    session: AsyncSession = Depends(get_db)
):
    """Get an order by ID"""
    repo = SQLAlchemyOrderRepository(session)
    order = await repo.get_by_id(order_id)
    
    if not order:
        raise HTTPException(status_code=404, detail="Order not found")
    
    return OrderResponse.model_validate(order)


@router.post("/", response_model=OrderResponse, status_code=201)
async def create_order(
    order_data: OrderCreate,
    session: AsyncSession = Depends(get_db)
):
    """Create a new order"""
    from src.domain.entities import Order
    
    repo = SQLAlchemyOrderRepository(session)
    
    # Create order entity
    order = Order(
        customer_name=order_data.customer_name,
        customer_phone=order_data.customer_phone,
        delivery_lat=order_data.delivery_lat,
        delivery_lon=order_data.delivery_lon,
        delivery_address=order_data.delivery_address,
        zone_id=order_data.zone_id,
        status=OrderStatus.PENDING,
        estimated_prep_minutes=order_data.estimated_prep_minutes,
        priority=order_data.priority,
        notes=order_data.notes
    )
    
    created_order = await repo.create(order)
    return OrderResponse.model_validate(created_order)


@router.put("/{order_id}", response_model=OrderResponse)
async def update_order(
    order_id: int,
    order_data: OrderUpdate,
    session: AsyncSession = Depends(get_db)
):
    """Update an order"""
    repo = SQLAlchemyOrderRepository(session)
    
    # Check if order exists
    order = await repo.get_by_id(order_id)
    if not order:
        raise HTTPException(status_code=404, detail="Order not found")
    
    # Update fields
    update_data = order_data.model_dump(exclude_unset=True)
    for field, value in update_data.items():
        setattr(order, field, value)
    
    updated_order = await repo.update(order)
    return OrderResponse.model_validate(updated_order)


@router.delete("/{order_id}", status_code=204)
async def delete_order(
    order_id: int,
    session: AsyncSession = Depends(get_db)
):
    """Delete an order"""
    repo = SQLAlchemyOrderRepository(session)
    
    # Check if order exists
    order = await repo.get_by_id(order_id)
    if not order:
        raise HTTPException(status_code=404, detail="Order not found")
    
    await repo.delete(order_id)
