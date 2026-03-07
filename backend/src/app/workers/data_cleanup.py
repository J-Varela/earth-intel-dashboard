"""Data retention cleanup worker for old earthquake records."""
import asyncio
import logging
from datetime import datetime, timedelta, timezone
from sqlalchemy import delete
from sqlalchemy.orm import Session

from src.app.models.earthquake import Earthquake

logger = logging.getLogger(__name__)


async def cleanup_old_earthquakes(
    db_factory,
    retention_days: int,
    cleanup_interval_hours: int = 24
) -> None:
    """
    Periodically remove earthquake records older than retention_days.
    
    Args:
        db_factory: Database session factory (e.g., SessionLocal)
        retention_days: Number of days to keep records. 0 = keep forever.
        cleanup_interval_hours: How often to run cleanup (in hours)
    """
    if retention_days <= 0:
        logger.info("Data retention disabled (retention_days = 0). Cleanup worker will not run.")
        return
    
    logger.info(
        f"Data retention cleanup worker started: "
        f"keeping {retention_days} days of data, "
        f"running every {cleanup_interval_hours} hours"
    )
    
    interval_seconds = cleanup_interval_hours * 3600
    
    while True:
        try:
            # Calculate cutoff timestamp (in milliseconds, as stored in DB)
            cutoff_date = datetime.now(timezone.utc) - timedelta(days=retention_days)
            cutoff_ms = int(cutoff_date.timestamp() * 1000)
            
            logger.info(
                f"Running cleanup: removing earthquakes older than "
                f"{retention_days} days ({cutoff_date.isoformat()})"
            )
            
            # Perform cleanup in database
            db: Session = db_factory()
            try:
                # Delete old records
                result = db.execute(
                    delete(Earthquake).where(Earthquake.time_ms < cutoff_ms)
                )
                deleted_count = result.rowcount  # type: ignore[attr-defined]
                db.commit()
                
                if deleted_count > 0:
                    logger.info(f"Cleanup completed: removed {deleted_count} old earthquake records")
                else:
                    logger.debug("Cleanup completed: no old records to remove")
                    
            except Exception as e:
                db.rollback()
                logger.error(f"Error during cleanup: {e}", exc_info=True)
            finally:
                db.close()
                
        except Exception as e:
            logger.error(f"Unexpected error in cleanup worker: {e}", exc_info=True)
        
        # Wait before next cleanup
        logger.debug(f"Next cleanup in {cleanup_interval_hours} hours")
        await asyncio.sleep(interval_seconds)
