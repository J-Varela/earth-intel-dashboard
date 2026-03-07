"""Tests for rate limiter module."""
import pytest
import time
from src.app.core.rate_limiter import RateLimiter


@pytest.mark.unit
class TestRateLimiter:
    """Tests for RateLimiter class."""
    
    def test_initialization(self):
        """Test rate limiter initialization."""
        limiter = RateLimiter(max_requests_per_minute=60)
        assert limiter.max_requests == 60
        assert limiter.window_seconds == 60
        assert len(limiter.requests) == 0
    
    def test_first_request_allowed(self):
        """Test that first request is always allowed."""
        limiter = RateLimiter(max_requests_per_minute=5)
        assert limiter.is_allowed("192.168.1.1") is True
    
    def test_allows_requests_under_limit(self):
        """Test that requests under limit are allowed."""
        limiter = RateLimiter(max_requests_per_minute=5)
        ip = "192.168.1.1"
        
        # Make 5 requests (at limit)
        for _ in range(5):
            assert limiter.is_allowed(ip) is True
    
    def test_blocks_requests_over_limit(self):
        """Test that requests over limit are blocked."""
        limiter = RateLimiter(max_requests_per_minute=5)
        ip = "192.168.1.1"
        
        # Make 5 requests (at limit)
        for _ in range(5):
            limiter.is_allowed(ip)
        
        # 6th request should be blocked
        assert limiter.is_allowed(ip) is False
    
    def test_different_ips_tracked_separately(self):
        """Test that different IPs are tracked separately."""
        limiter = RateLimiter(max_requests_per_minute=3)
        
        ip1 = "192.168.1.1"
        ip2 = "192.168.1.2"
        
        # Make 3 requests from IP1 (at limit)
        for _ in range(3):
            assert limiter.is_allowed(ip1) is True
        
        # IP1 should be blocked
        assert limiter.is_allowed(ip1) is False
        
        # IP2 should still be allowed
        assert limiter.is_allowed(ip2) is True
    
    def test_none_ip_always_allowed(self):
        """Test that None IP is always allowed."""
        limiter = RateLimiter(max_requests_per_minute=1)
        
        # Multiple requests with None IP should all be allowed
        assert limiter.is_allowed(None) is True
        assert limiter.is_allowed(None) is True
        assert limiter.is_allowed(None) is True
    
    def test_get_remaining(self):
        """Test getting remaining requests."""
        limiter = RateLimiter(max_requests_per_minute=5)
        ip = "192.168.1.1"
        
        # Initially should have all requests available
        assert limiter.get_remaining(ip) == 5
        
        # After 2 requests
        limiter.is_allowed(ip)
        limiter.is_allowed(ip)
        assert limiter.get_remaining(ip) == 3
        
        # After all requests used
        limiter.is_allowed(ip)
        limiter.is_allowed(ip)
        limiter.is_allowed(ip)
        assert limiter.get_remaining(ip) == 0
    
    def test_cleanup_old_requests(self):
        """Test that old requests are cleaned up."""
        limiter = RateLimiter(max_requests_per_minute=5)
        ip = "192.168.1.1"
        
        # Make a request
        limiter.is_allowed(ip)
        assert len(limiter.requests[ip]) == 1
        
        # Force cleanup by setting old timestamp
        limiter.requests[ip][0] = time.time() - 65  # 65 seconds ago
        
        # Make another request (should clean up old one)
        limiter.is_allowed(ip)
        
        # Should only have 1 request (the new one)
        assert len(limiter.requests[ip]) == 1
    
    def test_cleanup_inactive_ips(self):
        """Test cleanup of inactive IPs."""
        limiter = RateLimiter(max_requests_per_minute=5)
        
        # Add requests for multiple IPs
        limiter.is_allowed("192.168.1.1")
        limiter.is_allowed("192.168.1.2")
        limiter.is_allowed("192.168.1.3")
        
        assert len(limiter.requests) == 3
        
        # Force all requests to be old
        current_time = time.time()
        for ip in limiter.requests:
            limiter.requests[ip] = [current_time - 3700]  # Over an hour ago
        
        # Run cleanup
        limiter.cleanup_inactive(max_age_seconds=3600)
        
        # All IPs should be removed
        assert len(limiter.requests) == 0
    
    def test_sliding_window(self):
        """Test that rate limiting uses a sliding window."""
        limiter = RateLimiter(max_requests_per_minute=2)
        ip = "192.168.1.1"
        
        # Make 2 requests (at limit)
        limiter.is_allowed(ip)
        limiter.is_allowed(ip)
        
        # Should be blocked
        assert limiter.is_allowed(ip) is False
        
        # Simulate time passing (61 seconds)
        # In a real test, we'd use time mocking, but for unit test we manipulate the data
        limiter.requests[ip][0] = time.time() - 61
        
        # Should be allowed again (old request dropped from window)
        assert limiter.is_allowed(ip) is True
