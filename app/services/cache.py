import json
import redis.asyncio as redis
from typing import Optional, Dict
from app.core.config import settings

class PolicyCacheService:
    """
    Handles fast retrieval of Tenant Security Policies.
    For local MVP testing (if Redis is not running locally), it falls back to a dict.
    """
    def __init__(self):
        self.redis = redis.from_url(settings.REDIS_URL, decode_responses=True)
        self._fallback_cache: Dict[str, dict] = {}

    async def get_policy(self, api_key: str) -> Optional[dict]:
        try:
            data = await self.redis.get(f"policy:{api_key}")
            if data:
                return json.loads(data)
            return None
        except Exception:
            return self._fallback_cache.get(f"policy:{api_key}")

    async def set_policy(self, api_key: str, policy_data: dict, ttl_seconds: int = 900):
        try:
            await self.redis.setex(
                f"policy:{api_key}",
                ttl_seconds,
                json.dumps(policy_data)
            )
        except Exception:
            self._fallback_cache[f"policy:{api_key}"] = policy_data

    async def invalidate_policy(self, api_key: str):
        try:
            await self.redis.delete(f"policy:{api_key}")
        except Exception:
            if f"policy:{api_key}" in self._fallback_cache:
                del self._fallback_cache[f"policy:{api_key}"]

# Singleton instance
policy_cache = PolicyCacheService()
