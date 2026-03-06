"""Tests for database models."""
import pytest
from sqlalchemy.exc import IntegrityError

from app.models.earthquake import Earthquake


@pytest.mark.unit
class TestEarthquakeModel:
    """Tests for Earthquake model."""
    
    def test_create_earthquake(self, test_db):
        """Test creating an earthquake record."""
        earthquake = Earthquake(
            usgs_id="us7000test1",
            magnitude=5.2,
            place="10km SE of Los Angeles, CA",
            time_ms=1234567890000,
            longitude=-118.2437,
            latitude=34.0522,
            depth_km=10.5,
        )
        
        test_db.add(earthquake)
        test_db.commit()
        test_db.refresh(earthquake)
        
        assert earthquake.id is not None
        assert earthquake.usgs_id == "us7000test1"
        assert earthquake.magnitude == 5.2
        assert earthquake.place == "10km SE of Los Angeles, CA"
        assert earthquake.time_ms == 1234567890000
        assert earthquake.longitude == -118.2437
        assert earthquake.latitude == 34.0522
        assert earthquake.depth_km == 10.5
    
    def test_earthquake_unique_usgs_id(self, test_db):
        """Test that usgs_id must be unique."""
        earthquake1 = Earthquake(
            usgs_id="us7000duplicate",
            magnitude=5.0,
            place="Test Location 1",
            time_ms=1234567890000,
            longitude=-118.0,
            latitude=34.0,
            depth_km=10.0,
        )
        
        earthquake2 = Earthquake(
            usgs_id="us7000duplicate",  # Same ID
            magnitude=6.0,
            place="Test Location 2",
            time_ms=1234567890000,
            longitude=-119.0,
            latitude=35.0,
            depth_km=15.0,
        )
        
        test_db.add(earthquake1)
        test_db.commit()
        
        test_db.add(earthquake2)
        
        with pytest.raises(IntegrityError):
            test_db.commit()
    
    def test_earthquake_nullable_magnitude(self, test_db):
        """Test that magnitude can be null."""
        earthquake = Earthquake(
            usgs_id="us7000nomag",
            magnitude=None,
            place="Unknown magnitude",
            time_ms=1234567890000,
            longitude=-118.0,
            latitude=34.0,
            depth_km=10.0,
        )
        
        test_db.add(earthquake)
        test_db.commit()
        test_db.refresh(earthquake)
        
        assert earthquake.magnitude is None
    
    def test_earthquake_nullable_place(self, test_db):
        """Test that place can be null."""
        earthquake = Earthquake(
            usgs_id="us7000noplace",
            magnitude=5.0,
            place=None,
            time_ms=1234567890000,
            longitude=-118.0,
            latitude=34.0,
            depth_km=10.0,
        )
        
        test_db.add(earthquake)
        test_db.commit()
        test_db.refresh(earthquake)
        
        assert earthquake.place is None
    
    def test_earthquake_required_fields(self, test_db):
        """Test that required fields must be provided."""
        from sqlalchemy.exc import IntegrityError
        
        # Missing required field: usgs_id (has unique constraint)
        earthquake = Earthquake(
            # usgs_id missing
            magnitude=5.0,
            place="Test",
            time_ms=1234567890000,
            longitude=-118.0,
            latitude=34.0,
            depth_km=10.0,
        )
        
        test_db.add(earthquake)
        # Should fail on commit due to missing required field or constraint
        with pytest.raises((IntegrityError, TypeError)):
            test_db.commit()
    
    def test_query_earthquakes_by_usgs_id(self, test_db):
        """Test querying earthquakes by usgs_id."""
        earthquake = Earthquake(
            usgs_id="us7000query",
            magnitude=5.0,
            place="Test",
            time_ms=1234567890000,
            longitude=-118.0,
            latitude=34.0,
            depth_km=10.0,
        )
        
        test_db.add(earthquake)
        test_db.commit()
        
        result = test_db.query(Earthquake).filter_by(usgs_id="us7000query").first()
        
        assert result is not None
        assert result.usgs_id == "us7000query"
    
    def test_query_earthquakes_ordered_by_time(self, test_db):
        """Test querying earthquakes ordered by time."""
        eq1 = Earthquake(
            usgs_id="us7000old",
            magnitude=5.0,
            place="Old",
            time_ms=1000000000000,
            longitude=-118.0,
            latitude=34.0,
            depth_km=10.0,
        )
        
        eq2 = Earthquake(
            usgs_id="us7000new",
            magnitude=6.0,
            place="New",
            time_ms=2000000000000,
            longitude=-119.0,
            latitude=35.0,
            depth_km=15.0,
        )
        
        test_db.add(eq1)
        test_db.add(eq2)
        test_db.commit()
        
        results = test_db.query(Earthquake).order_by(Earthquake.time_ms.desc()).all()
        
        assert len(results) == 2
        assert results[0].usgs_id == "us7000new"
        assert results[1].usgs_id == "us7000old"
    
    def test_multiple_earthquakes(self, test_db, sample_earthquake_data):
        """Test adding multiple earthquakes."""
        for data in sample_earthquake_data:
            earthquake = Earthquake(**data)
            test_db.add(earthquake)
        
        test_db.commit()
        
        count = test_db.query(Earthquake).count()
        assert count == len(sample_earthquake_data)
    
    def test_earthquake_float_precision(self, test_db):
        """Test that float values maintain precision."""
        earthquake = Earthquake(
            usgs_id="us7000precise",
            magnitude=5.234567,
            place="Precision Test",
            time_ms=1234567890000,
            longitude=-118.243765,
            latitude=34.052234,
            depth_km=10.567890,
        )
        
        test_db.add(earthquake)
        test_db.commit()
        test_db.refresh(earthquake)
        
        # Check reasonable precision (SQLite may not preserve exact float values)
        assert abs(earthquake.magnitude - 5.234567) < 0.0001
        assert abs(earthquake.longitude - (-118.243765)) < 0.0001
        assert abs(earthquake.latitude - 34.052234) < 0.0001
        assert abs(earthquake.depth_km - 10.567890) < 0.0001
