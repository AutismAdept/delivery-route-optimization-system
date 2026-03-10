export interface LocationInput {
  name: string;
  latitude?: number;
  longitude?: number;
}

export interface OptimizeRouteRequest {
  warehouse: LocationInput;
  deliveries: LocationInput[];
  vehicle_efficiency?: number;
  fuel_cost_per_liter?: number;
  num_vehicles?: number;
}

export interface Stop {
  sequence_number: number;
  address: string;
  latitude: number;
  longitude: number;
  distance_from_previous?: number;
  time_from_previous?: number;
  cumulative_distance?: number;
  cumulative_time?: number;
}

export interface OptimizeRouteResponse {
  route_id: number;
  warehouse: LocationInput;
  stops: Stop[];
  total_distance: number;
  estimated_time: number;
  estimated_fuel_liters: number;
  estimated_fuel_cost: number;
  optimization_algorithm: string;
  optimization_time: number;
  created_at: string;
}

const API_BASE = 'http://localhost:8000/api/v1';

export async function optimizeRoute(request: OptimizeRouteRequest): Promise<OptimizeRouteResponse> {
  const response = await fetch(`${API_BASE}/optimize-route`, {
    method: 'POST',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify(request),
  });

  if (!response.ok) {
    throw new Error(`API error: ${response.statusText}`);
  }

  return response.json();
}

export async function geocodeAddress(address: string): Promise<{ latitude: number; longitude: number }> {
  const response = await fetch(`${API_BASE}/geocode-address`, {
    method: 'POST',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify({ address }),
  });

  if (!response.ok) {
    throw new Error('Geocoding failed');
  }

  return response.json();
}