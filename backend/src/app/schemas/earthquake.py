from pydantic import BaseModel


class EarthquakeOut(BaseModel):
    usgs_id: str
    magnitude: float | None
    place: str | None
    time_ms: int
    longitude: float
    latitude: float
    depth_km: float