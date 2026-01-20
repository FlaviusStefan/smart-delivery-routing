"""
Application configuration using Pydantic Settings
"""
from functools import lru_cache
from typing import List

from pydantic import Field, validator
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    """Application settings loaded from environment variables"""
    
    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        case_sensitive=False,
        protected_namespaces=('settings_',)  # Avoid conflict with model_ prefix
    )
    
    # Database
    database_url: str = Field(
        default="postgresql+asyncpg://delivery_user:delivery_pass_123@localhost:5432/smart_delivery",
        description="Async PostgreSQL connection string"
    )
    database_pool_size: int = Field(default=20, ge=5, le=100)
    database_max_overflow: int = Field(default=10, ge=0, le=50)
    
    # Redis
    redis_url: str = Field(default="redis://localhost:6379/0")
    redis_cache_ttl: int = Field(default=3600, ge=60)
    
    # OSRM
    osrm_url: str = Field(default="http://localhost:5000")
    
    # Security
    secret_key: str = Field(
        default="change-this-in-production-to-a-secure-random-key-min-32-chars",
        min_length=32
    )
    jwt_algorithm: str = Field(default="HS256")
    jwt_expiration_minutes: int = Field(default=1440, ge=15)
    
    # Application
    environment: str = Field(default="development")
    debug: bool = Field(default=True)
    log_level: str = Field(default="INFO")
    api_prefix: str = Field(default="/api/v1")
    
    # ML Model
    model_path: str = Field(default="./models")
    model_type: str = Field(default="lightgbm")
    prediction_cache_ttl: int = Field(default=3600, ge=300)
    demand_model_path: str = Field(
        default="data/models/demand_model.pkl",
        description="Path to trained demand prediction model"
    )
    route_model_path: str = Field(
        default="data/models/route_model.pkl",
        description="Path to trained route optimization model"
    )
    
    # Routing
    default_courier_capacity: int = Field(default=20, ge=5, le=100)
    max_route_duration_minutes: int = Field(default=480, ge=60)
    routing_timeout_seconds: int = Field(default=10, ge=1, le=60)
    
    # Simulation
    simulation_start_hour: int = Field(default=8, ge=0, le=23)
    simulation_end_hour: int = Field(default=20, ge=1, le=24)
    default_order_prep_time_minutes: int = Field(default=15, ge=0)
    
    # CORS
    cors_origins: List[str] = Field(
        default=["http://localhost:3000", "http://localhost:8080", "http://localhost:19006"]
    )
    
    @validator("cors_origins", pre=True)
    def parse_cors_origins(cls, v):
        """Parse comma-separated CORS origins"""
        if isinstance(v, str):
            return [origin.strip() for origin in v.split(",")]
        return v
    
    @property
    def is_production(self) -> bool:
        """Check if running in production environment"""
        return self.environment.lower() == "production"
    
    @property
    def is_development(self) -> bool:
        """Check if running in development environment"""
        return self.environment.lower() == "development"


@lru_cache()
def get_settings() -> Settings:
    """
    Get cached settings instance
    
    Uses lru_cache to avoid reading .env file multiple times
    """
    return Settings()


# Export for easy import
settings = get_settings()
