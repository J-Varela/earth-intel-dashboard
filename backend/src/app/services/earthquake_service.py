import httpx
import logging

logger = logging.getLogger(__name__)

USGS_URL = "https://earthquake.usgs.gov/earthquakes/feed/v1.0/summary/all_hour.geojson"


async def fetch_usgs_hour() -> dict:
    async with httpx.AsyncClient(timeout=15) as client:
        r = await client.get(USGS_URL)
        r.raise_for_status()
        return r.json()


def parse_quakes(geojson: dict) -> list[dict]:
    out = []
    skipped = 0
    
    for f in geojson.get("features", []):
        try:
            props = f.get("properties") or {}
            geom = f.get("geometry") or {}
            coords = geom.get("coordinates") or []

            usgs_id = f.get("id")
            if not usgs_id:
                skipped += 1
                continue
            
            # Validate coordinates exist and are valid
            if len(coords) < 3 or any(c is None for c in coords[:3]):
                logger.warning(f"Invalid coordinates for {usgs_id}")
                skipped += 1
                continue

            out.append(
                {
                    "usgs_id": usgs_id,
                    "magnitude": props.get("mag"),
                    "place": props.get("place"),
                    "time_ms": props.get("time"),
                    "longitude": float(coords[0]),
                    "latitude": float(coords[1]),
                    "depth_km": float(coords[2]),
                }
            )
        except (ValueError, TypeError, IndexError) as e:
            logger.error(f"Failed to parse quake feature: {e}")
            skipped += 1
            continue
    
    if skipped > 0:
        logger.info(f"Parsed {len(out)} quakes, skipped {skipped}")
    
    return out
    