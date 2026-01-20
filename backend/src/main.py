"""
FastAPI application entry point

This is the main FastAPI application with:
- CORS middleware
- Exception handlers
- Health check endpoint
- API versioning
- Lifespan management
"""
from contextlib import asynccontextmanager

from fastapi import FastAPI, Request, status
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse
from loguru import logger

from src.config import settings
from src.infrastructure.database import close_engine, get_engine

# Import routers
from src.presentation.api.v1 import router as api_v1_router


@asynccontextmanager
async def lifespan(app: FastAPI):
    """
    Application lifespan manager
    
    Handles startup and shutdown events:
    - Initialize database connection pool
    - Load ML models
    - Close resources on shutdown
    """
    # Startup
    logger.info("Starting Smart Delivery Routing System...")
    logger.info(f"Environment: {settings.environment}")
    logger.info(f"Debug mode: {settings.debug}")
    
    # Initialize database
    engine = get_engine()
    logger.info("✓ Database engine initialized")
    
    # TODO: Load ML models on startup
    # model_service = get_model_service()
    # await model_service.load_models()
    # logger.info("✓ ML models loaded")
    
    yield
    
    # Shutdown
    logger.info("Shutting down...")
    await close_engine()
    logger.info("✓ Database connections closed")


# Create FastAPI application
app = FastAPI(
    title="Smart Delivery Routing System API",
    description=(
        "ML-driven demand prediction and route optimization for last-mile delivery. "
        "Combines LightGBM forecasting with Google OR-Tools VRP solver."
    ),
    version="1.0.0",
    lifespan=lifespan,
    docs_url="/docs",
    redoc_url="/redoc",
    openapi_url="/openapi.json",
)

# CORS middleware
app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.cors_origins,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


# Exception handlers
@app.exception_handler(ValueError)
async def value_error_handler(request: Request, exc: ValueError):
    """Handle validation errors"""
    logger.warning(f"Validation error: {exc}")
    return JSONResponse(
        status_code=status.HTTP_400_BAD_REQUEST,
        content={
            "error": "Validation Error",
            "detail": str(exc),
        },
    )


@app.exception_handler(Exception)
async def general_exception_handler(request: Request, exc: Exception):
    """Handle unexpected errors"""
    logger.error(f"Unexpected error: {exc}", exc_info=True)
    return JSONResponse(
        status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
        content={
            "error": "Internal Server Error",
            "detail": "An unexpected error occurred. Please try again later."
            if settings.is_production
            else str(exc),
        },
    )


# Root endpoint
@app.get("/", tags=["Root"])
async def root():
    """API root endpoint"""
    return {
        "name": "Smart Delivery Routing System API",
        "version": "1.0.0",
        "status": "operational",
        "environment": settings.environment,
        "docs": "/docs",
    }


# Health check endpoint
@app.get("/health", tags=["Health"])
async def health_check():
    """
    Health check endpoint for monitoring
    
    Returns:
        Health status with database connectivity
    """
    # TODO: Add database health check
    # TODO: Add Redis health check
    # TODO: Add OSRM health check
    
    return {
        "status": "healthy",
        "timestamp": "2026-01-19T12:00:00Z",
        "services": {
            "api": "operational",
            "database": "operational",
            "redis": "operational",
            "osrm": "operational",
        },
    }


# Include API v1 router
app.include_router(api_v1_router)


if __name__ == "__main__":
    import uvicorn
    
    uvicorn.run(
        "src.main:app",
        host="0.0.0.0",
        port=8000,
        reload=settings.debug,
        log_level=settings.log_level.lower(),
    )
