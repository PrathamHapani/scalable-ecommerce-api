from fastapi import APIRouter
from fastapi.responses import JSONResponse

from core import settings
from core.cache import ping_redis
from core.middleware import check_database_health
from schemas.base import HealthResponse

router = APIRouter(prefix="/monitoring", tags=["Monitoring"])


@router.get("/health", response_model=HealthResponse)
def check_system_health():
    db_ok = check_database_health()
    redis_ok = ping_redis()
    healthy = db_ok
    payload = {
        "status": "healthy" if healthy else "degraded",
        "app": settings.APP_NAME,
        "version": settings.APP_VERSION,
        "database": "up" if db_ok else "down",
        "redis": "up" if redis_ok else "down",
        "msg": "System health check",
    }
    return JSONResponse(content=payload, status_code=200 if healthy else 503)
