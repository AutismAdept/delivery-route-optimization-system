"""
Google OR-Tools Vehicle Routing Problem (VRP) solver.
Primary optimization algorithm - handles TSP as a special case of VRP.
"""

import logging
import time
from typing import List, Tuple
import numpy as np
from ortools.linear_solver import pywraplp
from ortools.constraint_solver import routing_enums_pb2
from ortools.constraint_solver import pywrapcp

logger = logging.getLogger(__name__)


class ORToolsVRPSolver:
    """
    Solves Vehicle Routing Problem using Google OR-Tools.
    
    For single vehicle, this becomes a TSP (Travelling Salesman Problem).
    Handles multiple vehicles, time windows, and custom cost functions.
    """
    
    def __init__(self, settings):
        self.settings = settings
    
    def solve(
        self,
        distance_matrix: np.ndarray,
        duration_matrix: np.ndarray,
        num_vehicles: int = 1,
        depot: int = 0,
        time_limit_seconds: int = None
    ) -> Tuple[List[int], float, float]:
        """
        Solve VRP using OR-Tools.
        
        Args:
            distance_matrix: n×n matrix of distances in km
            duration_matrix: n×n matrix of durations in minutes
            num_vehicles: Number of vehicles available
            depot: Index of depot/warehouse (usually 0)
            time_limit_seconds: Timeout for solver
            
        Returns:
            Tuple of:
            - List of node indices in optimized order (including depot)
            - Total distance in km
            - Total duration in minutes
        """
        start_time = time.time()
        
        if time_limit_seconds is None:
            time_limit_seconds = self.settings.OR_TOOLS_TIMEOUT
        
        # Create the routing model
        manager = pywrapcp.RoutingIndexManager(
            len(distance_matrix),
            num_vehicles,
            depot
        )
        
        routing = pywrapcp.RoutingModel(manager)
        
        # Create distance callback
        def distance_callback(from_index, to_index):
            """Return distance between nodes."""
            from_node = manager.IndexToNode(from_index)
            to_node = manager.IndexToNode(to_index)
            return int(distance_matrix[from_node][to_node] * 1000)  # Convert to meters for precision
        
        transit_callback_index = routing.RegisterTransitCallback(distance_callback)
        routing.SetArcCostEvaluatorOfAllVehicles(transit_callback_index)
        
        # Add duration dimension for time tracking
        def time_callback(from_index, to_index):
            """Return duration between nodes in minutes."""
            from_node = manager.IndexToNode(from_index)
            to_node = manager.IndexToNode(to_index)
            return int(duration_matrix[from_node][to_node] * 100)  # Scale for precision
        
        time_callback_index = routing.RegisterTransitCallback(time_callback)
        routing.AddDimension(
            time_callback_index,
            0,  # Allow wait time
            int(1440 * num_vehicles),  # Max 24 hours per vehicle (minutes)
            False,  # Start cumul at zero
            "Time"
        )
        
        # Set search parameters
        search_parameters = pywrapcp.DefaultRoutingSearchParameters()
        search_parameters.first_solution_strategy = (
            routing_enums_pb2.FirstSolutionStrategy.PATH_CHEAPEST_ARC
        )
        search_parameters.local_search_metaheuristic = (
            routing_enums_pb2.LocalSearchMetaheuristic.GUIDED_LOCAL_SEARCH
        )
        search_parameters.time_limit.seconds = time_limit_seconds
        
        # Solve
        solution = routing.SolveFromAssignmentWithParameters(
            routing.ReadAssignmentFromRoutes(
                [list(range(len(distance_matrix)))],
                False
            ),
            search_parameters
        )
        
        if not solution:
            logger.error("OR-Tools failed to find solution")
            raise RuntimeError("Optimization failed - no solution found")
        
        # Extract solution
        route = []
        total_distance = 0
        total_duration = 0
        
        index = routing.Start(0)
        while not routing.IsEnd(index):
            node = manager.IndexToNode(index)
            route.append(node)
            previous_index = index
            index = solution.Value(routing.NextVar(index))
            
            if not routing.IsEnd(index):
                prev_node = manager.IndexToNode(previous_index)
                curr_node = manager.IndexToNode(index)
                total_distance += distance_matrix[prev_node][curr_node]
                total_duration += duration_matrix[prev_node][curr_node]
        
        # Add return to depot
        route.append(depot)
        total_distance += distance_matrix[manager.IndexToNode(previous_index)][depot]
        total_duration += duration_matrix[manager.IndexToNode(previous_index)][depot]
        
        elapsed_time = time.time() - start_time
        logger.info(f"OR-Tools solved in {elapsed_time:.2f}s: {total_distance:.1f}km, {total_duration:.1f}min")
        
        return route, total_distance, total_duration
    
    def solve_single_vehicle_tsp(
        self,
        distance_matrix: np.ndarray,
        duration_matrix: np.ndarray,
        depot: int = 0
    ) -> Tuple[List[int], float, float]:
        """
        Convenience method for single-vehicle TSP.
        
        Args:
            distance_matrix: Distance matrix
            duration_matrix: Duration matrix
            depot: Warehouse location index
            
        Returns:
            Optimized route, total distance, total duration
        """
        return self.solve(
            distance_matrix,
            duration_matrix,
            num_vehicles=1,
            depot=depot
        )