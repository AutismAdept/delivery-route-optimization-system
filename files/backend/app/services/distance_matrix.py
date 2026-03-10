"""
Distance matrix generation using OpenRouteService API.
Provides distance and time data between all delivery points.
"""

import logging
import math
from typing import List, Tuple, Dict
import httpx
import numpy as np
from app.utils.cache import CacheManager
from app.config import get_settings

logger = logging.getLogger(__name__)


class DistanceMatrixService:
    """
    Generates distance and duration matrices for route optimization.
    Uses OpenRouteService API (free tier available).
    Implements caching to reduce API calls.
    """
    
    ORS_MATRIX_URL = "https://api.openrouteservice.org/v2/matrix/{mode}"
    
    def __init__(self):
        self.settings = get_settings()
        self.cache = CacheManager()
        self.client = httpx.Client(timeout=30.0)
    
    def _get_matrix_cache_key(self, coordinates: List[Tuple[float, float]]) -> str:
        """Generate cache key from coordinates."""
        coords_str = "|".join(f"{lat},{lng}" for lat, lng in coordinates)
        return f"distance_matrix:{coords_str}"
    
    async def get_distance_matrix(
        self, 
        coordinates: List[Tuple[float, float]],
        mode: str = "driving"
    ) -> Tuple[np.ndarray, np.ndarray]:
        """
        Get distance and duration matrices.
        
        Args:
            coordinates: List of (lat, lng) tuples
            mode: "driving", "walking", or "cycling"
            
        Returns:
            Tuple of (distance_matrix, duration_matrix) in km and seconds
            
        Raises:
            ValueError: If API call fails
        """
        # Check cache
        cache_key = self._get_matrix_cache_key(coordinates)
        cached = self.cache.get(cache_key)
        if cached:
            logger.info(f"Distance matrix cache hit for {len(coordinates)} locations")
            return cached
        
        # Validate input
        if len(coordinates) > 50:
            # OpenRouteService free tier limit
            logger.warning(f"Distance matrix request exceeds safe limit ({len(coordinates)})")
        
        # Build request
        locations = [[lng, lat] for lat, lng in coordinates]  # ORS uses [lng, lat]
        payload = {
            "locations": locations,
            "metrics": ["distance", "duration"],
            "units": "km"
        }
        
        try:
            headers = {}
            if self.settings.OPENROUTESERVICE_API_KEY:
                headers["Authorization"] = self.settings.OPENROUTESERVICE_API_KEY
            
            url = self.ORS_MATRIX_URL.format(mode=mode)
            response = self.client.post(url, json=payload, headers=headers)
            response.raise_for_status()
            data = response.json()
            
            distances = np.array(data["distances"])
            durations = np.array(data["durations"]) / 60  # Convert to minutes
            
            # Cache the matrices
            self.cache.set(cache_key, (distances, durations), ttl=self.settings.CACHE_TTL)
            
            logger.info(f"Generated distance matrix for {len(coordinates)} locations")
            return distances, durations
            
        except httpx.RequestError as e:
            logger.error(f"Distance matrix API error: {e}")
            # Fallback to haversine distance
            logger.warning("Falling back to haversine distance calculation")
            return self._haversine_fallback(coordinates)
    
    def _haversine_fallback(self, coordinates: List[Tuple[float, float]]) -> Tuple[np.ndarray, np.ndarray]:
        """
        Fallback distance calculation using Haversine formula.
        Only provides approximate distances, not actual road distances.
        
        Args:
            coordinates: List of (lat, lng) tuples
            
        Returns:
            Tuple of (distance_matrix, duration_matrix)
        """
        n = len(coordinates)
        distances = np.zeros((n, n))
        
        for i in range(n):
            for j in range(n):
                if i != j:
                    distances[i, j] = self._haversine_distance(
                        coordinates[i], coordinates[j]
                    )
        
        # Estimate duration: assume avg speed of 40 km/h
        durations = (distances / 40) * 60  # minutes
        
        logger.warning("Using haversine fallback - results are approximate")
        return distances, durations
    
    @staticmethod
    def _haversine_distance(
        coord1: Tuple[float, float], 
        coord2: Tuple[float, float]
    ) -> float:
        """
        Calculate distance between two coordinates using Haversine formula.
        
        Args:
            coord1: (latitude, longitude)
            coord2: (latitude, longitude)
            
        Returns:
            Distance in kilometers
        """
        lat1, lng1 = coord1
        lat2, lng2 = coord2
        
        R = 6371  # Earth's radius in km
        
        lat1_rad = math.radians(lat1)
        lat2_rad = math.radians(lat2)
        delta_lat = math.radians(lat2 - lat1)
        delta_lng = math.radians(lng2 - lng1)
        
        a = (math.sin(delta_lat / 2) ** 2 +
             math.cos(lat1_rad) * math.cos(lat2_rad) * math.sin(delta_lng / 2) ** 2)
        c = 2 * math.asin(math.sqrt(a))
        
        return R * c