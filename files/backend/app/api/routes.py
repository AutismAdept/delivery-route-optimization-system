"""
REST API routes for optimization service.
"""

import logging
from typing import Optional
from fastapi import APIRouter, HTTPException, Depends, BackgroundTasks
from sqlalchemy.orm import Session

from app.models.schemas import (
    OptimizeRouteRequest, OptimizeRouteResponse, GeocodeRequest, GeocodeResponse
)
from app.models.database import Route as RouteModel
from app.services.optimization import RouteOptimizationService
from app.services.geocoding import GeocodingService
from app.models.database import Base
from app.config import get_settings

logger = logging.getLogger(__name__)

router = APIRouter(prefix="/api/v1", tags=["optimization"])

# Services
optimization_service = RouteOptimizationService()
geocoding_service = GeocodingService()


@router.post(
    "/optimize-route",
    response_model=OptimizeRouteResponse,
    summary="Optimize delivery route",
    description="Calculate the most efficient delivery route"
)
async def optimize_route(
    request: OptimizeRouteRequest,
    background_tasks: BackgroundTasks
) -> OptimizeRouteResponse:
    """
    Optimize a delivery route.
    
    Accepts warehouse location and list of delivery addresses,
    returns optimized sequence with distance, time, and cost estimates.
    
    Example:
    ```json
    {
      "warehouse": {"name": "123 Industrial Ave"},
      "deliveries": [
        {"name": "45 Maple Street"},
        {"name": "221 Oak Lane"}
      ],
      "vehicle_efficiency": 12.0,
      "fuel_cost_per_liter": 1.50
    }
    ```
    """
    try:
        settings = get_settings()
        
        # Validate input
        if len(request.deliveries) < settings.MIN_DELIVERY_STOPS:
            raise HTTPException(
                status_code=400,
                detail=f"Minimum {settings.MIN_DELIVERY_STOPS} deliveries required"
            )
        if len(request.deliveries) > settings.MAX_DELIVERY_STOPS:
            raise HTTPException(
                status_code=400,
                detail=f"Maximum {settings.MAX_DELIVERY_STOPS} deliveries allowed"
            )
        
        # Run optimization
        response = await optimization_service.optimize_route(request)
        return response
    
    except ValueError as e:
        logger.error(f"Validation error: {str(e)}")
        raise HTTPException(status_code=400, detail=str(e))
    except RuntimeError as e:
        logger.error(f"Optimization error: {str(e)}")
        raise HTTPException(status_code=500, detail="Optimization failed")
    except Exception as e:
        logger.error(f"Unexpected error: {str(e)}", exc_info=True)
        raise HTTPException(status_code=500, detail="Internal server error")


@router.post(
    "/geocode-address",
    response_model=GeocodeResponse,
    summary="Geocode an address"
)
async def geocode_address(request: GeocodeRequest) -> GeocodeResponse:
    """Convert address to coordinates."""
    try:
        return await geocoding_service.geocode_address(request.address)
    except ValueError as e:
        raise HTTPException(status_code=400, detail=str(e))


@router.get(
    "/health",
    summary="Health check",
    description="Service health and API version"
)
async def health_check():
    """System health check endpoint."""
    settings = get_settings()
    return {
        "status": "healthy",
        "api_version": settings.API_VERSION,
        "app_name": settings.APP_NAME
    }