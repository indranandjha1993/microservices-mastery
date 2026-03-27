"""Redis caching layer for product data."""

import json
import logging
from typing import Optional, Any
import redis.asyncio as redis

from app.config import ProductServiceConfig

logger = logging.getLogger(__name__)
config = ProductServiceConfig()


class ProductCache:
    """Manages Redis caching for products and categories."""

    def __init__(self):
        """Initialize cache."""
        self.redis_client: Optional[redis.Redis] = None

    async def connect(self) -> None:
        """Connect to Redis."""
        try:
            self.redis_client = await redis.from_url(
                config.REDIS_URL,
                encoding="utf8",
                decode_responses=True,
            )
            await self.redis_client.ping()
            logger.info("Connected to Redis cache")
        except Exception as e:
            logger.error(f"Failed to connect to Redis: {e}")
            self.redis_client = None

    async def disconnect(self) -> None:
        """Disconnect from Redis."""
        if self.redis_client:
            await self.redis_client.close()
            logger.info("Disconnected from Redis cache")

    async def get(self, key: str) -> Optional[Any]:
        """Get value from cache."""
        if not self.redis_client:
            return None

        try:
            value = await self.redis_client.get(key)
            if value:
                return json.loads(value)
            return None
        except Exception as e:
            logger.warning(f"Cache get error for key {key}: {e}")
            return None

    async def set(self, key: str, value: Any, ttl: int = None) -> bool:
        """Set value in cache."""
        if not self.redis_client:
            return False

        try:
            ttl = ttl or config.REDIS_TTL
            await self.redis_client.setex(
                key,
                ttl,
                json.dumps(value, default=str),
            )
            return True
        except Exception as e:
            logger.warning(f"Cache set error for key {key}: {e}")
            return False

    async def delete(self, key: str) -> bool:
        """Delete value from cache."""
        if not self.redis_client:
            return False

        try:
            await self.redis_client.delete(key)
            return True
        except Exception as e:
            logger.warning(f"Cache delete error for key {key}: {e}")
            return False

    async def delete_pattern(self, pattern: str) -> int:
        """Delete all keys matching a pattern."""
        if not self.redis_client:
            return 0

        try:
            keys = await self.redis_client.keys(pattern)
            if keys:
                return await self.redis_client.delete(*keys)
            return 0
        except Exception as e:
            logger.warning(f"Cache delete pattern error for {pattern}: {e}")
            return 0

    async def clear(self) -> bool:
        """Clear all cache."""
        if not self.redis_client:
            return False

        try:
            await self.redis_client.flushdb()
            logger.info("Cache cleared")
            return True
        except Exception as e:
            logger.warning(f"Cache clear error: {e}")
            return False

    # Product-specific methods
    def _product_key(self, product_id: str) -> str:
        return f"product:{product_id}"

    def _category_key(self, category_id: str) -> str:
        return f"category:{category_id}"

    def _inventory_key(self, product_id: str) -> str:
        return f"inventory:{product_id}"

    async def get_product(self, product_id: str) -> Optional[dict]:
        """Get cached product."""
        return await self.get(self._product_key(product_id))

    async def set_product(self, product_id: str, product: dict) -> bool:
        """Cache a product."""
        return await self.set(self._product_key(product_id), product)

    async def invalidate_product(self, product_id: str) -> bool:
        """Invalidate product cache."""
        return await self.delete(self._product_key(product_id))

    async def get_category(self, category_id: str) -> Optional[dict]:
        """Get cached category."""
        return await self.get(self._category_key(category_id))

    async def set_category(self, category_id: str, category: dict) -> bool:
        """Cache a category."""
        return await self.set(self._category_key(category_id), category)

    async def invalidate_category(self, category_id: str) -> bool:
        """Invalidate category cache."""
        result = await self.delete(self._category_key(category_id))
        # Also invalidate all products in this category
        await self.delete_pattern("product:*")
        return result

    async def get_inventory(self, product_id: str) -> Optional[dict]:
        """Get cached inventory."""
        return await self.get(self._inventory_key(product_id))

    async def set_inventory(self, product_id: str, inventory: dict) -> bool:
        """Cache inventory."""
        return await self.set(self._inventory_key(product_id), inventory)

    async def invalidate_inventory(self, product_id: str) -> bool:
        """Invalidate inventory cache."""
        return await self.delete(self._inventory_key(product_id))


# Global cache instance
_cache_instance: Optional[ProductCache] = None


async def get_cache() -> ProductCache:
    """Get the global cache instance."""
    global _cache_instance
    if _cache_instance is None:
        _cache_instance = ProductCache()
        await _cache_instance.connect()
    return _cache_instance
