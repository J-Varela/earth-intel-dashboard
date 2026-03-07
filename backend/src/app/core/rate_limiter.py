"""Simple in-memory rate limiter for WebSocket connections."""
import time
import logging
from collections import defaultdict
from typing import Optional

logger = logging.getLogger(__name__)


class RateLimiter:
    """
    Simple sliding window rate limiter.
    Tracks connection attempts per IP address.
    """

    def __init__(self, max_requests_per_minute: int = 60):
        """
        Initialize rate limiter.

        Args:
            max_requests_per_minute: Maximum number of requests allowed per minute per IP.
        """
        self.max_requests = max_requests_per_minute
        self.requests: defaultdict[str, list[float]] = defaultdict(list)
        self.window_seconds = 60

    def _cleanup_old_requests(self, ip: str, current_time: float) -> None:
        """Remove requests older than the time window."""
        cutoff_time = current_time - self.window_seconds
        self.requests[ip] = [
            req_time for req_time in self.requests[ip] if req_time > cutoff_time
        ]

    def is_allowed(self, ip: Optional[str]) -> bool:
        """
        Check if a request from the given IP is allowed.

        Args:
            ip: IP address to check. If None, allows request.

        Returns:
            True if request is allowed, False if rate limit exceeded.
        """
        if not ip:
            # If we can't determine IP, allow the request
            return True

        current_time = time.time()

        # Clean up old requests
        self._cleanup_old_requests(ip, current_time)

        # Check if under limit
        if len(self.requests[ip]) >= self.max_requests:
            logger.warning(
                f"Rate limit exceeded for IP {ip}: "
                f"{len(self.requests[ip])} requests in last {self.window_seconds}s"
            )
            return False

        # Record this request
        self.requests[ip].append(current_time)
        return True

    def get_remaining(self, ip: Optional[str]) -> int:
        """Get remaining requests for an IP."""
        if not ip:
            return self.max_requests

        current_time = time.time()
        self._cleanup_old_requests(ip, current_time)
        return max(0, self.max_requests - len(self.requests[ip]))

    def cleanup_inactive(self, max_age_seconds: int = 3600) -> None:
        """
        Remove IPs that haven't made requests in max_age_seconds.
        Call this periodically to prevent memory growth.
        """
        current_time = time.time()
        cutoff_time = current_time - max_age_seconds

        ips_to_remove = [
            ip
            for ip, times in self.requests.items()
            if not times or max(times) < cutoff_time
        ]

        for ip in ips_to_remove:
            del self.requests[ip]

        if ips_to_remove:
            logger.debug(f"Cleaned up {len(ips_to_remove)} inactive IPs from rate limiter")
