"""
Fuel consumption and cost estimation.
"""

import logging
from typing import Tuple
from pydantic import BaseModel

logger = logging.getLogger(__name__)


class FuelCostEstimate(BaseModel):
    """Fuel cost estimation result."""
    total_distance_km: float
    vehicle_efficiency_km_per_liter: float
    fuel_consumed_liters: float
    cost_per_liter: float
    total_fuel_cost: float


class FuelCalculationService:
    """
    Calculates fuel consumption and estimated costs.
    
    Model:
        Fuel = Distance / Efficiency
        Cost = Fuel * Price per Liter
    
    Extensible for future:
    - Idle time fuel consumption
    - Engine warm-up consumption
    - Trailer weight impact
    - Driver behavior factors
    """
    
    @staticmethod
    def calculate_fuel_cost(
        total_distance_km: float,
        vehicle_efficiency_km_per_liter: float,
        cost_per_liter: float
    ) -> FuelCostEstimate:
        """
        Calculate fuel consumption and cost.
        
        Args:
            total_distance_km: Total route distance
            vehicle_efficiency_km_per_liter: Vehicle fuel efficiency
            cost_per_liter: Fuel cost per liter
            
        Returns:
            FuelCostEstimate with detailed breakdown
        """
        fuel_consumed = total_distance_km / vehicle_efficiency_km_per_liter
        total_cost = fuel_consumed * cost_per_liter
        
        logger.info(
            f"Fuel calculation: {total_distance_km:.1f}km / {vehicle_efficiency_km_per_liter} "
            f"km/l = {fuel_consumed:.2f}L @ €{cost_per_liter}/L = €{total_cost:.2f}"
        )
        
        return FuelCostEstimate(
            total_distance_km=total_distance_km,
            vehicle_efficiency_km_per_liter=vehicle_efficiency_km_per_liter,
            fuel_consumed_liters=fuel_consumed,
            cost_per_liter=cost_per_liter,
            total_fuel_cost=total_cost
        )
    
    @staticmethod
    def calculate_idle_time_consumption(
        idle_minutes: float,
        engine_consumption_ml_per_minute: float = 0.3
    ) -> float:
        """
        Calculate fuel consumed during idle (engine running, not moving).
        
        Args:
            idle_minutes: Minutes of idle time
            engine_consumption_ml_per_minute: Engine idle consumption
            
        Returns:
            Fuel consumed in liters
            
        Note:
            Typical idle consumption: 0.2-0.4 L/hour
        """
        idle_liters = (idle_minutes / 60) * (engine_consumption_ml_per_minute * 0.06)
        return idle_liters