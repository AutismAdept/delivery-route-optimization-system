import React from 'react';
import { OptimizeRouteResponse } from '../services/api';
import '../styles/ResultsDashboard.css';

interface Props {
  results: OptimizeRouteResponse;
}

export default function ResultsDashboard({ results }: Props) {
  const formatTime = (minutes: number) => {
    const hours = Math.floor(minutes / 60);
    const mins = Math.round(minutes % 60);
    return hours > 0 ? `${hours}h ${mins}m` : `${mins}m`;
  };

  return (
    <div className="results-dashboard">
      <h2>Optimization Results</h2>
      
      <div className="metrics-grid">
        <div className="metric-card">
          <span className="label">Total Distance</span>
          <span className="value">{results.total_distance.toFixed(1)} km</span>
        </div>
        
        <div className="metric-card">
          <span className="label">Estimated Time</span>
          <span className="value">{formatTime(results.estimated_time)}</span>
        </div>
        
        <div className="metric-card">
          <span className="label">Fuel Used</span>
          <span className="value">{results.estimated_fuel_liters.toFixed(2)} L</span>
        </div