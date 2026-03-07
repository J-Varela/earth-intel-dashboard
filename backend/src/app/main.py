import asyncio
import logging
from contextlib import asynccontextmanager
from fastapi import FastAPI, WebSocket, WebSocketDisconnect
from fastapi.middleware.cors import CORSMiddleware

from app.api.routes.health import router as health_router
from app.core.config import settings
from app.core.websocket_manager import WebSocketManager
from app.db.session import SessionLocal
from app.workers.earthquake_stream import earthquake_stream_loop

# Configure logging
logging.basicConfig(
    level=getattr(logging, settings.LOG_LEVEL.upper()),
    format="%(asctime)s - %(name)s - %(levelname)s - %(message)s"
)
logger = logging.getLogger(__name__)

ws_manager = WebSocketManager()


@asynccontextmanager
async def lifespan(app: FastAPI):
    logger.info("Starting application startup event...")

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

    try:
        yield
    finally:
        logger.info("Starting application shutdown...")
        if hasattr(app.state, "stream_task"):
            logger.info("Cancelling earthquake stream task...")
            app.state.stream_task.cancel()
            try:
                await app.state.stream_task
            except asyncio.CancelledError:
                logger.info("Earthquake stream task cancelled successfully")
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


@app.websocket("/ws")
async def websocket_endpoint(ws: WebSocket):
    logger.info(f"WebSocket connection attempt from {ws.client}")
    await ws_manager.connect(ws)
    logger.info(f"WebSocket connected: {ws.client}")
    
    # Send initial data - recent earthquakes from DB
    try:
        logger.info("Opening database session for initial data...")
        db = SessionLocal()
        try:
            from sqlalchemy import desc
            from app.models.earthquake import Earthquake
            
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
