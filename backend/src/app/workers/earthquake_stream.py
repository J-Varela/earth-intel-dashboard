import asyncio
import logging
from sqlalchemy import select
from sqlalchemy.orm import Session
from sqlalchemy.exc import IntegrityError

from src.app.models.earthquake import Earthquake
from src.app.services.earthquake_service import fetch_usgs_hour, parse_quakes

logger = logging.getLogger(__name__)


async def earthquake_stream_loop(db_factory, ws_manager, interval_seconds: int = 10):
    """
    Poll USGS every `interval_seconds`.
    Save new earthquakes to DB and broadcast them to all websocket clients.
    """
    logger.info("Earthquake stream loop started")
    while True:
        try:
            logger.info("Fetching earthquakes from USGS...")
            geo = await fetch_usgs_hour()
            quakes = parse_quakes(geo)
            logger.info(f"Parsed {len(quakes)} earthquakes from USGS")

            # DB work in a sync session (fine for v1)
            db: Session = db_factory()
            try:
                # Batch check for existing IDs (optimization)
                usgs_ids = [q["usgs_id"] for q in quakes]
                existing = db.execute(
                    select(Earthquake.usgs_id).where(Earthquake.usgs_id.in_(usgs_ids))
                ).scalars().all()
                existing_set = set(existing)
                
                logger.debug(f"Found {len(existing_set)} existing earthquakes out of {len(usgs_ids)}")

                # Only process new earthquakes
                new_items = []
                for q in quakes:
                    if q["usgs_id"] in existing_set:
                        continue
                    
                    try:
                        eq = Earthquake(**q)
                        db.add(eq)
                        new_items.append(q)
                    except Exception as e:
                        logger.error(f"Failed to add earthquake {q['usgs_id']}: {e}")
                        continue

                if new_items:
                    try:
                        db.commit()
                        logger.info(f"Found {len(new_items)} new earthquakes, broadcasting...")
                        # Broadcast in reverse chronological order (newest first)
                        new_items.sort(key=lambda x: x["time_ms"], reverse=True)
                        await ws_manager.broadcast_json(
                            {"type": "earthquakes:new", "items": new_items[:25]}
                        )
                    except IntegrityError as e:
                        # Handle race condition where another process inserted the same ID
                        db.rollback()
                        logger.warning(f"Integrity error during commit, likely race condition: {e}")
                else:
                    logger.info("No new earthquakes to broadcast")
            finally:
                db.close()

        except Exception as e:
            # don't crash the loop; just log
            logger.error(f"Earthquake stream error: {repr(e)}", exc_info=True)

        await asyncio.sleep(interval_seconds)