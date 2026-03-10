import React, { useState } from 'react';
import { OptimizeRouteRequest, OptimizeRouteResponse } from './services/api';
import AddressInput from './components/AddressInput';
import DeliveryList from './components/DeliveryList';
import OptimizeButton from './components/OptimizeButton';
import ResultsDashboard from './components/ResultsDashboard';
import RouteMap from './components/RouteMap';
import './App.css';

interface Delivery {
  id: string;
  name: string;
  latitude?: number;
  longitude?: number;
}

export default function App() {
  const [warehouse, setWarehouse] = useState<Delivery | null>(null);
  const [deliveries, setDeliveries] = useState<Delivery[]>([]);
  const [results, setResults] = useState<OptimizeRouteResponse | null>(null);
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const [vehicleEfficiency, setVehicleEfficiency] = useState(12.0);
  const [fuelCost, setFuelCost] = useState(1.50);

  const handleAddDelivery = (address: string) => {
    const newDelivery: Delivery = {
      id: `delivery-${Date.now()}`,
      name: address
    };
    setDeliveries([...deliveries, newDelivery]);
    setError(null);
  };

  const handleRemoveDelivery = (id: string) => {
    setDeliveries(deliveries.filter(d => d.id !== id));
  };

  const handleOptimize = async () => {
    if (!warehouse || deliveries.length < 2) {
      setError('Please set warehouse and add at least 2 deliveries');
      return;
    }

    setLoading(true);
    setError(null);

    try {
      const request: OptimizeRouteRequest = {
        warehouse: { name: warehouse.name },
        deliveries: deliveries.map(d => ({ name: d.name })),
        vehicle_efficiency: vehicleEfficiency,
        fuel_cost_per_liter: fuelCost,
        num_vehicles: 1
      };

      const apiResponse = await optimizeRoute(request);
      setResults(apiResponse);
    } catch (err) {
      setError(err instanceof Error ? err.message : 'Optimization failed');
    } finally {
      setLoading(false);
    }
  };

  return (
    <div className="app">
      <header className="app-header">
        <h1>🚚 Delivery Route Optimizer</h1>
        <p>Optimize your delivery routes in seconds</p>
      </header>

      <div className="app-container">
        <div className="left-panel">
          <section className="input-section">
            <h2>Warehouse Location</h2>
            <AddressInput
              onAddAddress={(addr) => setWarehouse({ id: 'warehouse', name: addr })}
              placeholder="Enter warehouse address"
            />
            {warehouse && <p className="selected">{warehouse.name}</p>}
          </section>

          <section className="delivery-section">
            <h2>Delivery Addresses</h2>
            <AddressInput
              onAddAddress={handleAddDelivery}
              placeholder="Enter delivery address"
            />
            <DeliveryList
              deliveries={deliveries}
              onRemove={handleRemoveDelivery}
            />
          </section>

          <section className="parameters-section">
            <h2>Vehicle Parameters</h2>
            <div className="param-group">
              <label>Fuel Efficiency (km/L):</label>
              <input
                type="number"
                value={vehicleEfficiency}
                onChange={(e) => setVehicleEfficiency(parseFloat(e.target.value))}
                min="1"
                step="0.1"
              />
            </div>
            <div className="param-group">
              <label>Fuel Cost (€/L):</label>
              <input
                type="number"
                value={fuelCost}
                onChange={(e) => setFuelCost(parseFloat(e.target.value))}
                min="0"
                step="0.01"
              />
            </div>
          </section>

          <OptimizeButton
            onClick={handleOptimize}
            loading={loading}
            disabled={!warehouse || deliveries.length < 2}
          />

          {error && <div className="error-message">{error}</div>}
        </div>

        <div className="right-panel">
          {results ? (
            <>
              <ResultsDashboard results={results} />
              <RouteMap results={results} />
            </>
          ) : (
            <div className="placeholder">
              <p>Optimize a route to see results</p>
            </div>
          )}
        </div>
      </div>
    </div>
  );
}

async function optimizeRoute(request: OptimizeRouteRequest): Promise<OptimizeRouteResponse> {
  const response = await fetch('http://localhost:8000/api/v1/optimize-route', {
    method: 'POST',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify(request),
  });

  if (!response.ok) {
    const error = await response.json();
    throw new Error(error.detail || 'Optimization failed');
  }

  return response.json();
}