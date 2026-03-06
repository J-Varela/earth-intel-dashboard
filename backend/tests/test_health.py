"""Tests for health check endpoint."""
import pytest
from unittest.mock import patch, Mock
from sqlalchemy.exc import OperationalError

from app.api.routes.health import health


@pytest.mark.unit
class TestHealthEndpoint:
    """Tests for health check endpoint."""
    
    def test_health_check_success(self, client):
        """Test health check returns 200 when database is accessible."""
        response = client.get("/health")
        
        assert response.status_code == 200
        data = response.json()
        assert data["status"] == "healthy"
        assert data["database"] == "connected"
    
    def test_health_check_database_error(self, client):
        """Test health check returns 503 when database is unavailable."""
        with patch("app.api.routes.health.engine") as mock_engine:
            mock_conn = Mock()
            mock_conn.execute.side_effect = OperationalError("DB Error", None, None)
            mock_engine.connect.return_value.__enter__.return_value = mock_conn
            
            response = client.get("/health")
            
            assert response.status_code == 503
            data = response.json()
            assert data["status"] == "unhealthy"
            assert data["database"] == "disconnected"
            assert "error" in data
    
    def test_health_check_connection_timeout(self, client):
        """Test health check handles connection timeout."""
        with patch("app.api.routes.health.engine") as mock_engine:
            mock_engine.connect.side_effect = TimeoutError("Connection timeout")
            
            response = client.get("/health")
            
            assert response.status_code == 503
            data = response.json()
            assert data["status"] == "unhealthy"
            assert data["database"] == "disconnected"
    
    def test_health_check_response_structure(self, client):
        """Test health check response has correct structure."""
        response = client.get("/health")
        
        data = response.json()
        assert "status" in data
        assert "database" in data
        assert data["status"] in ["healthy", "unhealthy"]
        assert data["database"] in ["connected", "disconnected", "unknown"]


@pytest.mark.integration
class TestHealthEndpointIntegration:
    """Integration tests for health endpoint."""
    
    def test_health_endpoint_accessible(self, client):
        """Test health endpoint is accessible."""
        response = client.get("/health")
        assert response.status_code in [200, 503]  # Either healthy or unhealthy
    
    def test_health_endpoint_content_type(self, client):
        """Test health endpoint returns JSON."""
        response = client.get("/health")
        assert response.headers["content-type"] == "application/json"
