"""Rate limiter using asyncio for controlling request frequency."""

import asyncio
import time
from typing import Optional


class RateLimiter:
    """
    Async rate limiter using token bucket algorithm.

    Limits the rate of operations to a specified number per second.
    """

    def __init__(self, rate: float, max_burst: Optional[int] = None):
        """
        Initialize rate limiter.

        Args:
            rate: Maximum operations per second
            max_burst: Maximum burst size (defaults to rate * 2)
        """
        self.rate = rate
        self.max_burst = max_burst or int(rate * 2) or 1
        self.tokens = float(self.max_burst)
        self.last_update = time.monotonic()
        self._lock = asyncio.Lock()

    async def acquire(self) -> None:
        """
        Acquire permission to perform an operation.

        Blocks until a token is available.
        """
        async with self._lock:
            while True:
                now = time.monotonic()
                elapsed = now - self.last_update
                self.last_update = now

                # Add tokens based on elapsed time
                self.tokens = min(self.max_burst, self.tokens + elapsed * self.rate)

                if self.tokens >= 1:
                    self.tokens -= 1
                    return

                # Wait for next token
                sleep_time = (1 - self.tokens) / self.rate
                await asyncio.sleep(sleep_time)

    async def __aenter__(self):
        """Context manager entry."""
        await self.acquire()
        return self

    async def __aexit__(self, exc_type, exc_val, exc_tb):
        """Context manager exit."""
        pass
