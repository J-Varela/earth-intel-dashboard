from sqlalchemy.orm import DeclarativeBase


class Base(DeclarativeBase):
    pass


# Import all models here to ensure they're registered with Base.metadata
from src.app.models.earthquake import Earthquake  # noqa: E402, F401