"""
API v1 router exports
"""
from fastapi import APIRouter
from .zones import router as zones_router
from .couriers import router as couriers_router
from .orders import router as orders_router
from .ml import router as ml_router

router = APIRouter(prefix="/api/v1")

router.include_router(zones_router)
router.include_router(couriers_router)
router.include_router(orders_router)
router.include_router(ml_router)
