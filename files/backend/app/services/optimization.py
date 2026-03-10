"""
Main route optimization service.
Orchestrates geocoding, distance matrix generation, and solving.
"""

import logging
import time
import hashlib
import json
from typing import List, Dict, Tuple
from datetime import datetime
import numpy as np
from sqlalchemy.orm import Session

from app.models.schemas import OptimizeRouteRequest, OptimizeRouteResponse, StopResponse
from app.models.database import Route, Stop
from app.services.geocoding import GeocodingService
from app.services.distance_matrix import DistanceMatrixService
from app.services.fuel_calculation import FuelCalculationService
from app.algorithms.or_tools_solver import ORToolsVRPSolver
from app.config import get_settings

logger = logging.getLogger(__name__)


class RouteOptimizationService:
    """
    End-to-end route optimization orchestrator.
    
    Pipeline:
    1. Geocode all addresses
    2. Generate distance matrix
    3. Optimize route with OR-Tools
    4. Calculate fuel costs
    5. Save to database
    6. Return formatted response
    """
    
    def __init__(self):
        self.settings = get_settings()
        self.geocoding = GeocodingService()
        self.distance_matrix_svc = DistanceMatrixService()
        self.fuel_calc = FuelCalculationService()
        self.or_tools = ORToolsVRPSolver(self.settings)
    
    def _generate_route_hash(self, request: OptimizeRouteRequest) -> str:
        """Generate hash of request for deduplication."""
        data = {
            "warehouse": request.warehouse.name,
            "deliveries": sorted([d.name for d in request.deliveries])
        }
        json_str = json.dumps(data, sort_keys=True)
        return hashlib.sha256(json_str.encode()).hexdigest()[:16]
    
    async def optimize_route(
        self,
        request: OptimizeRouteRequest,
        db: Session = None
    ) -> OptimizeRouteResponse:
        """
        Optimize delivery route.
        
        Args:
            request: Optimization request with addresses
            db: Database session for persistence
            
        Returns:
            OptimizeRouteResponse with optimized route
        """
        optimization_start = time.time()
        logger.info(f"Starting optimization: warehouse={request.warehouse.name}, "
                   f"deliveries={len(request.deliveries)}")
        
        try:
            # Step 1: Geocode all addresses
            logger.info("Step 1: Geocoding addresses")
            warehouse_coords = await self.geocoding.process_location_input(request.warehouse)
            delivery_coords = []
            for delivery in request.deliveries:
                coords = await self.geocoding.process_location_input(delivery)
                delivery_coords.append(coords)
            
            # Combine: warehouse is index 0, deliveries are 1..n
            all_coords = [warehouse_coords] + delivery_coords
            logger.info(f"Geocoded {len(all_coords)} locations")
            
            # Step 2: Generate distance matrix
            logger.info("Step 2: Generating distance matrix")
            distance_matrix, duration_matrix = await self.distance_matrix_svc.get_distance_matrix(all_coords)
            
            # Step 3: Optimize route
            logger.info("Step 3: Optimizing route with OR-Tools")
            optimized_sequence, total_distance, total_duration = self.or_tools.solve_single_vehicle_tsp(
                distance_matrix, duration_matrix, depot=0
            )
            
            # Step 4: Calculate fuel costs
            logger.info("Step 4: Calculating fuel costs")
            fuel_estimate = self.fuel_calc.calculate_fuel_cost(
                total_distance,
                request.vehicle_efficiency,
                request.fuel_cost_per_liter
            )
            
            # Step 5: Build response
            optimization_time = time.time() - optimization_start
            
            # Build stops with detailed info
            stops = []
            cumulative_distance = 0
            cumulative_time = 0
            
            for seq_num, node_idx in enumerate(optimized_sequence[:-1]):  # Exclude return to depot
                if node_idx == 0:
                    continue  # Skip warehouse in sequence
                
                delivery_idx = node_idx - 1  # Adjust index
                delivery = request.deliveries[delivery_idx]
                lat, lng = delivery_coords[delivery_idx]
                
                # Calculate distances from previous stop
                prev_idx = optimized_sequence[seq_num - 1] if seq_num > 0 else 0
                distance_from_prev = distance_matrix[prev_idx][node_idx]
                time_from_prev = duration_matrix[prev_idx][node_idx]
                
                cumulative_distance += distance_from_prev
                cumulative_time += time_from_prev
                
                stops.append(StopResponse(
                    sequence_number=seq_num,
                    address=delivery.name,
                    latitude=lat,
                    longitude=lng,
                    distance_from_previous=distance_from_prev,
                    time_from_previous=time_from_prev,
                    cumulative_distance=cumulative_distance,
                    cumulative_time=cumulative_time
                ))
            
            response = OptimizeRouteResponse(
                route_id=0,  # Will be set after DB save
                warehouse=request.warehouse,
                stops=stops,
                total_distance=total_distance,
                estimated_time=total_duration,
                estimated_fuel_liters=fuel_estimate.fuel_consumed_liters,
                estimated_fuel_cost=fuel_estimate.total_fuel_cost,
                optimization_algorithm="or-tools",
                optimization_time=optimization_time,
                created_at=datetime.utcnow()
            )
            
            # Step 6: Save to database (if provided)
            if db:
                route_obj = self._save_route_to_db(request, response, db, optimized_sequence)
                response.route_id = route_obj.id
            
            logger.info(f"Optimization complete in {optimization_time:.2f}s: "
                       f"{total_distance:.1f}km, {total_duration:.1f}min, €{fuel_estimate.total_fuel_cost:.2f}")
            
            return response
        
        except Exception as e:
            logger.error(f"Optimization failed: {str(e)}", exc_info=True)
            raise
    
    def _save_route_to_db(
        self,
        request: OptimizeRouteRequest,
        response: OptimizeRouteResponse,
        db: Session,
        optimized_sequence: List[int]
    ) -> Route:
        """Save optimized route to database."""
        route_hash = self._generate_route_hash(request)
        
        # Check if route already exists
        existing = db.query(Route).filter(Route.route_hash == route_hash).first()
        if existing:
            logger.info(f"Route already optimized: {route_hash}")
            return existing
        
        # Create new route record
        route = Route(
            route_hash=route_hash,
            warehouse=request.warehouse.dict(),
            deliveries=[d.dict() for d in request.deliveries],
            vehicle_efficiency=request.vehicle_efficiency,
            fuel_cost_per_liter=request.fuel_cost_per_liter,
            num_vehicles=request.num_vehicles,
            optimized_sequence=optimized_sequence,
            total_distance=response.total_distance,
            estimated_time=response.estimated_time,
            estimated_fuel_cost=response.estimated_fuel_cost,
            estimated_fuel_liters=response.estimated_fuel_liters,
            optimization_algorithm=response.optimization_algorithm,
            optimization_time=response.optimization_time
        )
        
        # Add stops
        for stop in response.stops:
            stop_obj = Stop(
                sequence_number=stop.sequence_number,
                address=stop.address,
                latitude=stop.latitude,
                longitude=stop.longitude,
                distance_from_previous=stop.distance_from_previous,
                time_from_previous=stop.time_from_previous,
                cumulative_distance=stop.cumulative_distance,
                cumulative_time=stop.cumulative_time
            )
            route.stops.append(stop_obj)
        
        db.add(route)
        db.commit()
        logger.info(f"Saved route to database: id={route.id}")
        
        return route