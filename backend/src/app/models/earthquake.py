from sqlalchemy import String, Float, BigInteger
from sqlalchemy.orm import Mapped, mapped_column

from src.app.db.base import Base


class Earthquake(Base):
    __tablename__ = "earthquakes"

    id: Mapped[int] = mapped_column(primary_key=True, autoincrement=True)

    # USGS provides a stable string id like "us7000...."
    usgs_id: Mapped[str] = mapped_column(String(64), unique=True, index=True)

    magnitude: Mapped[float | None] = mapped_column(Float, nullable=True)
    place: Mapped[str | None] = mapped_column(String(255), nullable=True)

    # epoch ms
    time_ms: Mapped[int] = mapped_column(BigInteger, index=True)

    # lon, lat, depth_km (USGS gives depth in km)
    longitude: Mapped[float] = mapped_column(Float)
    latitude: Mapped[float] = mapped_column(Float)
    depth_km: Mapped[float] = mapped_column(Float)