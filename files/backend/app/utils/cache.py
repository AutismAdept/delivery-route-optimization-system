"""
Simple caching layer supporting Redis and in-memory fallback.
"""

import logging
from typing import Any, Optional
import json
import pickle

logger = logging.getLogger(__name__)


class CacheManager:
    """
    Manage caching of expensive operations (distance matrices, geocoding).
    Uses Redis if available, falls back to in-memory dict.
    """
    
    def __init__(self, use_redis: bool = True):
        self.use_redis = use_redis
        self.in_memory = {}
        
        if use_redis:
            try:
                import redis
                self.redis_client = redis.Redis(
                    host="localhost",
                    port=6379,
                    db=0,
                    decode_responses=False
                )
                self.redis_client.ping()
                logger.info("Redis cache enabled")
            except Exception as e:
                logger.warning(f"Redis unavailable, using in-memory cache: {e}")
                self.use_redis = False
    
    def get(self, key: str) -> Optional[Any]:
        """Retrieve cached value."""
        if self.use_redis:
            try:
                value = self.redis_client.get(key)
                if value:
                    return pickle.loads(value)
            except Exception as e:
                logger.warning(f"Redis get failed: {e}")
        
        return self.in_memory.get(key)
    
    def set(self, key: str, value: Any, ttl: int = 3600) -> None:
        """Store cached value with TTL."""
        if self.use_redis:
            try:
                self.redis_client.setex(key, ttl, pickle.dumps(value))
                return
            except Exception as e:
                logger.warning(f"Redis set failed: {e}")
        
        self.in_memory[key] = value
    
    def delete(self, key: str) -> None:
        """Delete cached value."""
        if self.use_redis:
            try:
                self.redis_client.delete(key)
                return
            except Exception as e:
                logger.warning(f"Redis delete failed: {e}")
        
        self.in_memory.pop(key, None)
    
    def clear(self) -> None:
        """Clear all cached values."""
        if self.use_redis:
            try:
                self.redis_client.flushdb()
                return
            except Exception as e:
                logger.warning(f"Redis clear failed: {e}")
        
        self.in_memory.clear()