"""
Pydantic models for request/response validation.
Ensures type safety and automatic API documentation.
"""

from typing import List, Optional
from pydantic import BaseModel, Field, validator
from datetime import datetime


class LocationInput(BaseModel):
    """Single location (warehouse or delivery point)."""
    name: str = Field(..., description="Location name or address")
    latitude: Optional[float] = Field(None, description="Latitude (optional, will be geocoded if not provided)")
    longitude: Optional[float] = Field(None, description="Longitude (optional, will be geocoded if not provided)")


class OptimizeRouteRequest(BaseModel):
    """Request for route optimization."""
    warehouse: LocationInput = Field(..., description="Warehouse/origin location")
    deliveries: List[LocationInput] = Field(..., description="List of delivery locations")
    
    # Optional parameters
    vehicle_efficiency: float = Field(12.0, description="Vehicle fuel efficiency in km/liter")
    fuel_cost_per_liter: float = Field(1.50, description="Fuel cost per liter")
    num_vehicles: int = Field(1, description="Number of vehicles available (for future multi-vehicle support)")
    
    # Constraints (for future implementation)
    time_windows: Optional[List[dict]] = Field(None, description="Delivery time windows")
    vehicle_capacity: Optional[int] = Field(None, description="Vehicle capacity in units")
    
    @validator('deliveries')
    def validate_deliveries_count(cls, v):
        if not v or len(v) < 2:
            raise ValueError("At least 2 delivery stops required")
        if len(v) > 200:
            raise ValueError("Maximum 200 delivery stops allowed")
        return v
    
    @validator('vehicle_efficiency', 'fuel_cost_per_liter')
    def validate_positive(cls, v):
        if v <= 0:
            raise ValueError("Must be positive")
        return v


class StopResponse(BaseModel):
    """Single stop in optimized route."""
    sequence_number: int
    address: str
    latitude: float
    longitude: float
    distance_from_previous: Optional[float] = None
    time_from_previous: Optional[float] = None
    cumulative_distance: Optional[float] = None
    cumulative_time: Optional[float] = None
    
    class Config:
        from_attributes = True


class OptimizeRouteResponse(BaseModel):
    """Response with optimized route details."""
    route_id: int
    warehouse: LocationInput
    stops: List[StopResponse]
    total_distance: float = Field(..., description="Total distance in kilometers")
    estimated_time: float = Field(..., description="Estimated travel time in minutes")
    estimated_fuel_liters: float
    estimated_fuel_cost: float
    optimization_algorithm: str
    optimization_time: float = Field(..., description="Time taken to optimize in seconds")
    created_at: datetime


class GeocodeRequest(BaseModel):
    """Request to geocode an address."""
    address: str


class GeocodeResponse(BaseModel):
    """Geocoded address response."""
    address: str
    latitude: float
    longitude: float
    confidence: float = Field(..., description="Confidence score 0-1")


class RouteMapData(BaseModel):
    """Data for map visualization."""
    warehouse: LocationInput
    stops: List[StopResponse]
    polyline: str  # Encoded polyline for route visualization