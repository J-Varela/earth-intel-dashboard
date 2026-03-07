import logging
from fastapi import APIRouter
from fastapi.responses import JSONResponse
from sqlalchemy import text

from src.app.db.session import engine

router = APIRouter(tags=["health"])
logger = logging.getLogger(__name__)


@router.get("/health")
def health():
    """
    Health check endpoint that verifies database connectivity.
    
    Returns:
        200: Service and database are healthy
        503: Service degraded or database unavailable
    """
    health_status = {
        "status": "healthy",
        "database": "unknown"
    }
    
    try:
        # Check database connectivity
        with engine.connect() as conn:
            conn.execute(text("SELECT 1"))
            health_status["database"] = "connected"
        
        return JSONResponse(
            status_code=200,
            content=health_status
        )
    except Exception as e:
        logger.error(f"Health check failed: {e}", exc_info=True)
        health_status["status"] = "unhealthy"
        health_status["database"] = "disconnected"
        health_status["error"] = str(e)
        
        return JSONResponse(
            status_code=503,
            content=health_status
        )