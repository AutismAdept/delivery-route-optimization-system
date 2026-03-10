"""
Configuration management for the optimization service.
Supports development, testing, and production environments.
"""

from typing import Optional
from pydantic_settings import BaseSettings
from functools import lru_cache


class Settings(BaseSettings):
    """Application configuration."""
    
    # API Configuration
    API_VERSION: str = "1.0.0"
    APP_NAME: str = "Delivery Route Optimization"
    DEBUG: bool = False
    
    # Server Configuration
    HOST: str = "0.0.0.0"
    PORT: int = 8000
    
    # Database Configuration
    DATABASE_URL: str = "sqlite:///./routes.db"
    SQLALCHEMY_ECHO: bool = False
    
    # Redis Configuration (caching)
    REDIS_URL: str = "redis://localhost:6379"
    CACHE_ENABLED: bool = True
    CACHE_TTL: int = 86400  # 24 hours
    
    # External APIs
    OPENROUTESERVICE_API_KEY: Optional[str] = None  # Optional for free tier
    GEOCODING_PROVIDER: str = "nominatim"  # "nominatim" (free) or "openrouteservice"
    
    # Optimization Parameters
    OR_TOOLS_TIMEOUT: int = 5  # seconds
    OR_TOOLS_FIRST_SOLUTION_STRATEGY: str = "PATH_CHEAPEST_ARC"
    OR_TOOLS_SEARCH_PARAMETERS: str = "USE_PATH_LKH"
    
    # Route Optimization Constraints
    MAX_DELIVERY_STOPS: int = 200
    MIN_DELIVERY_STOPS: int = 2
    DEFAULT_VEHICLE_EFFICIENCY: float = 12.0  # km/liter
    DEFAULT_FUEL_COST_PER_LITER: float = 1.50  # euros
    
    # Genetic Algorithm Parameters (fallback)
    GENETIC_POPULATION_SIZE: int = 100
    GENETIC_GENERATIONS: int = 500
    GENETIC_MUTATION_RATE: float = 0.1
    GENETIC_CROSSOVER_RATE: float = 0.8
    
    class Config:
        env_file = ".env"
        case_sensitive = True


@lru_cache()
def get_settings() -> Settings:
    """Get cached settings instance."""
    return Settings()