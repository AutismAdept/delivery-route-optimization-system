"""
SQLAlchemy ORM models for persisting optimization results.
"""

from datetime import datetime
from typing import List
from sqlalchemy import Column, Integer, String, Float, DateTime, JSON, ForeignKey
from sqlalchemy.ext.declarative import declarative_base
from sqlalchemy.orm import relationship

Base = declarative_base()


class Route(Base):
    """
    Persisted route optimization result.
    Allows users to retrieve previously calculated routes.
    """
    __tablename__ = "routes"
    
    id = Column(Integer, primary_key=True, index=True)
    route_hash = Column(String, unique=True, index=True)  # Hash of input for deduplication
    
    # Input data
    warehouse = Column(JSON)  # {"name": str, "lat": float, "lng": float}
    deliveries = Column(JSON)  # List of delivery points
    
    # Optimization parameters
    vehicle_efficiency = Column(Float, default=12.0)  # km/liter
    fuel_cost_per_liter = Column(Float, default=1.50)
    num_vehicles = Column(Integer, default=1)
    
    # Results
    optimized_sequence = Column(JSON)  # List of indices in optimized order
    total_distance = Column(Float)  # kilometers
    estimated_time = Column(Float)  # minutes
    estimated_fuel_cost = Column(Float)  # currency units
    estimated_fuel_liters = Column(Float)
    
    # Metadata
    optimization_algorithm = Column(String)  # "or-tools" or "genetic"
    optimization_time = Column(Float)  # seconds
    created_at = Column(DateTime, default=datetime.utcnow)
    updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)
    
    stops = relationship("Stop", back_populates="route", cascade="all, delete-orphan")
    
    def __repr__(self) -> str:
        return f"<Route(id={self.id}, distance={self.total_distance}km)>"


class Stop(Base):
    """
    Individual delivery stop within an optimized route.
    """
    __tablename__ = "stops"
    
    id = Column(Integer, primary_key=True, index=True)
    route_id = Column(Integer, ForeignKey("routes.id"), index=True)
    
    # Stop details
    sequence_number = Column(Integer)  # Order in route (1, 2, 3, ...)
    address = Column(String)
    latitude = Column(Float)
    longitude = Column(Float)
    
    # Calculated values
    distance_from_previous = Column(Float)  # km
    time_from_previous = Column(Float)  # minutes
    cumulative_distance = Column(Float)  # km from warehouse
    cumulative_time = Column(Float)  # minutes from warehouse
    
    route = relationship("Route", back_populates="stops")
    
    def __repr__(self) -> str:
        return f"<Stop(sequence={self.sequence_number}, address={self.address})>"