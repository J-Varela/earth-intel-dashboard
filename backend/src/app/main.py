import asyncio
import logging
from contextlib import asynccontextmanager
from fastapi import FastAPI, WebSocket, WebSocketDisconnect, WebSocketException, status
from fastapi.middleware.cors import CORSMiddleware

from src.app.api.routes.health import router as health_router
from src.app.core.config import settings
from src.app.core.websocket_manager import WebSocketManager
from src.app.core.rate_limiter import RateLimiter
from src.app.db.session import SessionLocal, engine
from src.app.db.base import Base
from src.app.workers.earthquake_stream import earthquake_stream_loop
from src.app.workers.data_cleanup import cleanup_old_earthquakes

# Configure logging
logging.basicConfig(
    level=getattr(logging, settings.LOG_LEVEL.upper()),
    format="%(asctime)s - %(name)s - %(levelname)s - %(message)s"
)
logger = logging.getLogger(__name__)

ws_manager = WebSocketManager(max_connections=settings.MAX_WS_CONNECTIONS)
rate_limiter = RateLimiter(max_requests_per_minute=settings.RATE_LIMIT_PER_MINUTE)


@asynccontextmanager
async def lifespan(app: FastAPI):
    logger.info("Starting application startup event...")

    # Create database tables if they don't exist
    try:
        logger.info("Ensuring database tables exist...")
        Base.metadata.create_all(bind=engine)
        logger.info("Database tables verified/created successfully")
    except Exception as e:
        logger.error(f"Failed to create database tables: {e}", exc_info=True)
        raise

    # Start earthquake stream task
    stream_task = asyncio.create_task(
        earthquake_stream_loop(
            db_factory=SessionLocal,
            ws_manager=ws_manager,
            interval_seconds=settings.USGS_POLL_INTERVAL
        )
    )
    app.state.stream_task = stream_task

    def task_done_callback(task):
        try:
            task.result()
        except asyncio.CancelledError:
            logger.info("Earthquake stream task cancelled")
        except Exception as e:
            logger.error(f"Earthquake stream task died with exception: {e}", exc_info=True)

    stream_task.add_done_callback(task_done_callback)
    logger.info(f"Earthquake stream task created and monitored: {stream_task}")

    # Start data cleanup task
    cleanup_task = asyncio.create_task(
        cleanup_old_earthquakes(
            db_factory=SessionLocal,
            retention_days=settings.DATA_RETENTION_DAYS,
            cleanup_interval_hours=settings.CLEANUP_INTERVAL_HOURS
        )
    )
    app.state.cleanup_task = cleanup_task

    def cleanup_done_callback(task):
        try:
            task.result()
        except asyncio.CancelledError:
            logger.info("Data cleanup task cancelled")
        except Exception as e:
            logger.error(f"Data cleanup task died with exception: {e}", exc_info=True)

    cleanup_task.add_done_callback(cleanup_done_callback)
    logger.info(f"Data cleanup task created and monitored: {cleanup_task}")

    try:
        yield
    finally:
        logger.info("Starting application shutdown...")
        
        # Cancel earthquake stream task
        if hasattr(app.state, "stream_task"):
            logger.info("Cancelling earthquake stream task...")
            app.state.stream_task.cancel()
            try:
                await app.state.stream_task
            except asyncio.CancelledError:
                logger.info("Earthquake stream task cancelled successfully")
        
        # Cancel cleanup task
        if hasattr(app.state, "cleanup_task"):
            logger.info("Cancelling data cleanup task...")
            app.state.cleanup_task.cancel()
            try:
                await app.state.cleanup_task
            except asyncio.CancelledError:
                logger.info("Data cleanup task cancelled successfully")
        
        logger.info("Application shutdown complete")


app = FastAPI(title="Earth Intel Dashboard", lifespan=lifespan)

# Add CORS middleware
app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.CORS_ORIGINS,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

app.include_router(health_router)


@app.get("/")
def read_root():
    return {
        "name": "Earth Intel API",
        "status": "running",
        "docs": "/docs",
        "health": "/health",
    }


async def handle_websocket(ws: WebSocket):
    """Common WebSocket handler for both /ws and /stream endpoints"""
    client_ip = ws.client.host if ws.client else None
    logger.info(f"WebSocket connection attempt from {client_ip}")
    
    # Rate limiting check
    if not rate_limiter.is_allowed(client_ip):
        logger.warning(f"Rate limit exceeded for {client_ip}")
        await ws.close(code=status.WS_1008_POLICY_VIOLATION, reason="Rate limit exceeded")
        return
    
    # Connect to WebSocket manager (handles connection limits)
    try:
        await ws_manager.connect(ws)
    except WebSocketException as e:
        logger.warning(f"Connection rejected for {client_ip}: {e.reason}")
        return
    
    logger.info(f"WebSocket connected: {client_ip}")
    
    # Send initial data - recent earthquakes from DB
    try:
        logger.info("Opening database session for initial data...")
        db = SessionLocal()
        try:
            from sqlalchemy import desc
            from src.app.models.earthquake import Earthquake
            
            logger.info("Querying recent earthquakes...")
            recent = db.query(Earthquake).order_by(desc(Earthquake.time_ms)).limit(25).all()
            logger.info(f"Found {len(recent)} earthquakes in database")
            
            if recent:
                items = [
                    {
                        "usgs_id": eq.usgs_id,
                        "magnitude": eq.magnitude,
                        "place": eq.place,
                        "time_ms": eq.time_ms,
                        "longitude": eq.longitude,
                        "latitude": eq.latitude,
                        "depth_km": eq.depth_km,
                    }
                    for eq in recent
                ]
                logger.info(f"Sending {len(items)} earthquakes to {ws.client}")
                await ws.send_json({"type": "earthquakes:new", "items": items})
                logger.info(f"Successfully sent {len(items)} initial earthquakes to {ws.client}")
            else:
                logger.warning("No earthquakes found in database to send")
        finally:
            db.close()
            logger.info("Database session closed")
    except Exception as e:
        logger.error(f"Error sending initial data: {e}", exc_info=True)
    
    try:
        while True:
            # keep connection alive; client can send pings or nothing
            message = await ws.receive_text()
            logger.debug(f"Received message from {ws.client}: {message}")
    except WebSocketDisconnect:
        logger.info(f"WebSocket disconnected gracefully: {ws.client}")
    except Exception as e:
        logger.error(f"WebSocket error from {ws.client}: {e}", exc_info=True)
    finally:
        ws_manager.disconnect(ws)
        logger.info(f"WebSocket cleanup complete for {ws.client}")


@app.websocket("/ws")
async def websocket_endpoint(ws: WebSocket):
    """WebSocket endpoint at /ws"""
    await handle_websocket(ws)


@app.websocket("/stream")
async def websocket_stream_endpoint(ws: WebSocket):
    """WebSocket endpoint at /stream (alias for /ws)"""
    await handle_websocket(ws)
