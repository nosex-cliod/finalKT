from slowapi import Limiter
from slowapi.util import get_remote_address

from app.core.config import settings

# Счётчики запросов хранятся в Redis (общие для всех воркеров uvicorn)
limiter = Limiter(
    key_func=get_remote_address,
    storage_uri=settings.rate_limit_storage_uri or settings.redis_url,
)
