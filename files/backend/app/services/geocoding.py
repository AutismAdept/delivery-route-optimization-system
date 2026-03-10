"""
Geocoding service for converting addresses to coordinates.
Supports multiple providers (Nominatim free tier as default).
"""

import logging
from typing import Optional, Tuple
import httpx
from functools import lru_cache
from app.models.schemas import GeocodeResponse, LocationInput
from app.utils.cache import CacheManager
from app.config import get_settings

logger = logging.getLogger(__name__)


class GeocodingService:
    """
    Converts addresses to coordinates using Nominatim (OpenStreetMap).
    Caches results to avoid duplicate API calls.
    """
    
    NOMINATIM_URL = "https://nominatim.openstreetmap.org/search"
    NOMINATIM_REVERSE_URL = "https://nominatim.openstreetmap.org/reverse"
    
    def __init__(self):
        self.settings = get_settings()
        self.cache = CacheManager()
        # Use httpx for async support
        self.client = httpx.Client(
            headers={"User-Agent": "delivery-route-optimization/1.0"},
            timeout=10.0
        )
    
    async def geocode_address(self, address: str) -> GeocodeResponse:
        """
        Convert address string to coordinates.
        
        Args:
            address: Street address to geocode
            
        Returns:
            GeocodeResponse with coordinates
            
        Raises:
            ValueError: If address cannot be geocoded
        """
        # Check cache first
        cached = self.cache.get(f"geocode:{address}")
        if cached:
            logger.info(f"Cache hit for geocoding: {address}")
            return cached
        
        # Query Nominatim
        params = {
            "q": address,
            "format": "json",
            "limit": 1
        }
        
        try:
            response = self.client.get(self.NOMINATIM_URL, params=params)
            response.raise_for_status()
            results = response.json()
            
            if not results:
                raise ValueError(f"No coordinates found for address: {address}")
            
            result = results[0]
            geocoded = GeocodeResponse(
                address=result.get("display_name", address),
                latitude=float(result["lat"]),
                longitude=float(result["lon"]),
                confidence=float(result.get("importance", 0.5))
            )
            
            # Cache the result
            self.cache.set(f"geocode:{address}", geocoded, ttl=86400)
            logger.info(f"Geocoded address: {address} -> ({geocoded.latitude}, {geocoded.longitude})")
            
            return geocoded
            
        except httpx.RequestError as e:
            logger.error(f"Geocoding API error: {e}")
            raise ValueError(f"Failed to geocode address: {address}")
    
    async def geocode_locations(self, locations: list[str]) -> dict:
        """
        Geocode multiple addresses in parallel.
        
        Args:
            locations: List of addresses to geocode
            
        Returns:
            Dict mapping addresses to coordinates
        """
        import asyncio
        
        results = {}
        tasks = [self.geocode_address(addr) for addr in locations]
        geocoded = await asyncio.gather(*tasks, return_exceptions=True)
        
        for addr, geo in zip(locations, geocoded):
            if isinstance(geo, Exception):
                logger.error(f"Failed to geocode {addr}: {geo}")
                raise ValueError(f"Geocoding failed for {addr}")
            results[addr] = geo
        
        return results
    
    async def process_location_input(self, location: LocationInput) -> Tuple[float, float]:
        """
        Extract or geocode coordinates from LocationInput.
        
        Args:
            location: LocationInput with optional lat/lng
            
        Returns:
            Tuple of (latitude, longitude)
        """
        if location.latitude is not None and location.longitude is not None:
            return location.latitude, location.longitude
        
        # Need to geocode
        geocoded = await self.geocode_address(location.name)
        return geocoded.latitude, geocoded.longitude