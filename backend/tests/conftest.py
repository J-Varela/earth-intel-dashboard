"""Pytest configuration and shared fixtures."""
import sys
from pathlib import Path
from unittest.mock import Mock

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker
from sqlalchemy.pool import StaticPool

# Add src to path
sys.path.insert(0, str(Path(__file__).parent.parent / "src"))

from app.db.base import Base
from app.main import app
from app.db.session import get_db


# Test database setup
@pytest.fixture(scope="function")
def test_db():
    """Create an in-memory SQLite database for testing."""
    engine = create_engine(
        "sqlite:///:memory:",
        connect_args={"check_same_thread": False},
        poolclass=StaticPool,
    )
    TestingSessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)
    
    # Create tables
    Base.metadata.create_all(bind=engine)
    
    db = TestingSessionLocal()
    try:
        yield db
    finally:
        db.close()
        Base.metadata.drop_all(bind=engine)


@pytest.fixture(scope="function")
def client(test_db):
    """FastAPI test client with test database."""
    def override_get_db():
        try:
            yield test_db
        finally:
            pass
    
    app.dependency_overrides[get_db] = override_get_db
    
    with TestClient(app) as test_client:
        yield test_client
    
    app.dependency_overrides.clear()


@pytest.fixture
def sample_usgs_geojson():
    """Sample USGS GeoJSON response."""
    return {
        "type": "FeatureCollection",
        "metadata": {
            "generated": 1234567890000,
            "url": "https://earthquake.usgs.gov/earthquakes/feed/v1.0/summary/all_hour.geojson",
            "title": "USGS All Earthquakes, Past Hour",
            "status": 200,
            "api": "1.10.3",
            "count": 2
        },
        "features": [
            {
                "type": "Feature",
                "properties": {
                    "mag": 5.2,
                    "place": "10km SE of Los Angeles, CA",
                    "time": 1234567890000,
                    "updated": 1234567890000,
                    "tz": None,
                    "url": "https://earthquake.usgs.gov/earthquakes/eventpage/us7000abc123",
                    "detail": "https://earthquake.usgs.gov/earthquakes/feed/v1.0/detail/us7000abc123.geojson",
                    "felt": None,
                    "cdi": None,
                    "mmi": None,
                    "alert": None,
                    "status": "reviewed",
                    "tsunami": 0,
                    "sig": 417,
                    "net": "us",
                    "code": "7000abc123",
                    "ids": ",us7000abc123,",
                    "sources": ",us,",
                    "types": ",origin,phase-data,",
                    "nst": None,
                    "dmin": None,
                    "rms": 0.92,
                    "gap": 42,
                    "magType": "mb",
                    "type": "earthquake"
                },
                "geometry": {
                    "type": "Point",
                    "coordinates": [-118.2437, 34.0522, 10.5]
                },
                "id": "us7000abc123"
            },
            {
                "type": "Feature",
                "properties": {
                    "mag": 3.1,
                    "place": "5km N of San Francisco, CA",
                    "time": 1234567800000,
                    "updated": 1234567800000,
                    "tz": None,
                    "url": "https://earthquake.usgs.gov/earthquakes/eventpage/us7000abc124",
                    "detail": "https://earthquake.usgs.gov/earthquakes/feed/v1.0/detail/us7000abc124.geojson",
                    "felt": None,
                    "cdi": None,
                    "mmi": None,
                    "alert": None,
                    "status": "automatic",
                    "tsunami": 0,
                    "sig": 146,
                    "net": "us",
                    "code": "7000abc124",
                    "ids": ",us7000abc124,",
                    "sources": ",us,",
                    "types": ",origin,phase-data,",
                    "nst": None,
                    "dmin": None,
                    "rms": 0.25,
                    "gap": 95,
                    "magType": "ml",
                    "type": "earthquake"
                },
                "geometry": {
                    "type": "Point",
                    "coordinates": [-122.4194, 37.7749, 8.2]
                },
                "id": "us7000abc124"
            }
        ]
    }


@pytest.fixture
def sample_earthquake_data():
    """Sample parsed earthquake data."""
    return [
        {
            "usgs_id": "us7000test1",
            "magnitude": 5.2,
            "place": "10km SE of Los Angeles, CA",
            "time_ms": 1234567890000,
            "longitude": -118.2437,
            "latitude": 34.0522,
            "depth_km": 10.5,
        },
        {
            "usgs_id": "us7000test2",
            "magnitude": 3.1,
            "place": "5km N of San Francisco, CA",
            "time_ms": 1234567800000,
            "longitude": -122.4194,
            "latitude": 37.7749,
            "depth_km": 8.2,
        }
    ]


@pytest.fixture
def mock_websocket():
    """Mock WebSocket connection."""
    ws = Mock()
    ws.client = ("127.0.0.1", 12345)
    ws.send_json = Mock()
    ws.accept = Mock()
    return ws
