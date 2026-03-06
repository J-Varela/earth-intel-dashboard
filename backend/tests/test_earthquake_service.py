"""Tests for earthquake service module."""
import pytest
from unittest.mock import AsyncMock, patch, Mock
import httpx

from app.services.earthquake_service import fetch_usgs_hour, parse_quakes


@pytest.mark.unit
class TestFetchUSGSHour:
    """Tests for fetch_usgs_hour function."""
    
    @pytest.mark.asyncio
    async def test_fetch_usgs_hour_success(self, sample_usgs_geojson):
        """Test successful fetch from USGS API."""
        mock_response = Mock()
        mock_response.json.return_value = sample_usgs_geojson
        mock_response.raise_for_status = Mock()
        
        with patch("httpx.AsyncClient") as mock_client:
            mock_client.return_value.__aenter__.return_value.get = AsyncMock(
                return_value=mock_response
            )
            
            result = await fetch_usgs_hour()
            
            assert result == sample_usgs_geojson
            assert result["type"] == "FeatureCollection"
            assert len(result["features"]) == 2
    
    @pytest.mark.asyncio
    async def test_fetch_usgs_hour_network_error(self):
        """Test handling of network errors."""
        with patch("httpx.AsyncClient") as mock_client:
            mock_client.return_value.__aenter__.return_value.get = AsyncMock(
                side_effect=httpx.RequestError("Network error")
            )
            
            with pytest.raises(httpx.RequestError):
                await fetch_usgs_hour()
    
    @pytest.mark.asyncio
    async def test_fetch_usgs_hour_http_error(self):
        """Test handling of HTTP errors."""
        mock_response = Mock()
        mock_response.raise_for_status.side_effect = httpx.HTTPStatusError(
            "404 Not Found", request=Mock(), response=Mock()
        )
        
        with patch("httpx.AsyncClient") as mock_client:
            mock_client.return_value.__aenter__.return_value.get = AsyncMock(
                return_value=mock_response
            )
            
            with pytest.raises(httpx.HTTPStatusError):
                await fetch_usgs_hour()


@pytest.mark.unit
class TestParseQuakes:
    """Tests for parse_quakes function."""
    
    def test_parse_quakes_success(self, sample_usgs_geojson):
        """Test successful parsing of valid GeoJSON."""
        result = parse_quakes(sample_usgs_geojson)
        
        assert len(result) == 2
        
        # Check first earthquake
        first = result[0]
        assert first["usgs_id"] == "us7000abc123"
        assert first["magnitude"] == 5.2
        assert first["place"] == "10km SE of Los Angeles, CA"
        assert first["time_ms"] == 1234567890000
        assert first["longitude"] == -118.2437
        assert first["latitude"] == 34.0522
        assert first["depth_km"] == 10.5
        
        # Check second earthquake
        second = result[1]
        assert second["usgs_id"] == "us7000abc124"
        assert second["magnitude"] == 3.1
    
    def test_parse_quakes_empty_features(self):
        """Test parsing with no features."""
        geojson = {
            "type": "FeatureCollection",
            "features": []
        }
        
        result = parse_quakes(geojson)
        assert result == []
    
    def test_parse_quakes_missing_id(self):
        """Test parsing skips features without ID."""
        geojson = {
            "features": [
                {
                    "properties": {"mag": 5.0, "place": "Test", "time": 123456},
                    "geometry": {"coordinates": [-118.0, 34.0, 10.0]}
                    # Missing "id" field
                }
            ]
        }
        
        result = parse_quakes(geojson)
        assert result == []
    
    def test_parse_quakes_invalid_coordinates(self):
        """Test parsing skips features with invalid coordinates."""
        geojson = {
            "features": [
                {
                    "id": "us7000test",
                    "properties": {"mag": 5.0, "place": "Test", "time": 123456},
                    "geometry": {"coordinates": [None, None, None]}  # Invalid
                }
            ]
        }
        
        result = parse_quakes(geojson)
        assert result == []
    
    def test_parse_quakes_missing_coordinates(self):
        """Test parsing skips features with missing coordinates."""
        geojson = {
            "features": [
                {
                    "id": "us7000test",
                    "properties": {"mag": 5.0, "place": "Test", "time": 123456},
                    "geometry": {"coordinates": []}  # Empty
                }
            ]
        }
        
        result = parse_quakes(geojson)
        assert result == []
    
    def test_parse_quakes_partial_data(self):
        """Test parsing with missing optional fields."""
        geojson = {
            "features": [
                {
                    "id": "us7000test",
                    "properties": {},  # Missing mag, place, time
                    "geometry": {"coordinates": [-118.0, 34.0, 10.0]}
                }
            ]
        }
        
        result = parse_quakes(geojson)
        
        assert len(result) == 1
        assert result[0]["usgs_id"] == "us7000test"
        assert result[0]["magnitude"] is None
        assert result[0]["place"] is None
        assert result[0]["time_ms"] is None
    
    def test_parse_quakes_malformed_feature(self):
        """Test parsing skips malformed features."""
        geojson = {
            "features": [
                {
                    "id": "us7000good",
                    "properties": {"mag": 5.0, "place": "Good", "time": 123456},
                    "geometry": {"coordinates": [-118.0, 34.0, 10.0]}
                },
                {
                    "id": "us7000bad",
                    # Missing required fields
                },
                {
                    "id": "us7000alsogood",
                    "properties": {"mag": 3.0, "place": "Also Good", "time": 123456},
                    "geometry": {"coordinates": [-120.0, 35.0, 5.0]}
                }
            ]
        }
        
        result = parse_quakes(geojson)
        
        # Should get 2 valid earthquakes, skip the bad one
        assert len(result) == 2
        assert result[0]["usgs_id"] == "us7000good"
        assert result[1]["usgs_id"] == "us7000alsogood"
    
    def test_parse_quakes_type_conversion(self):
        """Test proper type conversion for numeric fields."""
        geojson = {
            "features": [
                {
                    "id": "us7000test",
                    "properties": {"mag": "5.5", "place": "Test", "time": "123456"},
                    "geometry": {"coordinates": ["-118.5", "34.2", "10.0"]}
                }
            ]
        }
        
        result = parse_quakes(geojson)
        
        assert len(result) == 1
        # Should handle string to number conversion
        assert isinstance(result[0]["longitude"], float)
        assert isinstance(result[0]["latitude"], float)
        assert isinstance(result[0]["depth_km"], float)
