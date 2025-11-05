"""Async HTTP client with retry logic and rate limiting."""

import asyncio
from typing import Any, Dict, Optional

import httpx
from fake_useragent import UserAgent
from loguru import logger
from tenacity import (
    retry,
    stop_after_attempt,
    wait_exponential,
    retry_if_exception_type,
)

from ..config import Settings
from .rate_limiter import RateLimiter


class AsyncHTTPClient:
    """
    Async HTTP client with rate limiting, retries, and random user agents.
    """

    def __init__(self, settings: Settings):
        """
        Initialize HTTP client.

        Args:
            settings: Application settings
        """
        self.settings = settings
        self.rate_limiter = RateLimiter(settings.rate_limit_per_second)
        self.semaphore = asyncio.Semaphore(settings.max_concurrent_requests)
        self.ua = UserAgent() if settings.use_random_user_agent else None
        self._client: Optional[httpx.AsyncClient] = None

    async def __aenter__(self):
        """Async context manager entry."""
        await self.start()
        return self

    async def __aexit__(self, exc_type, exc_val, exc_tb):
        """Async context manager exit."""
        await self.close()

    async def start(self) -> None:
        """Initialize the HTTP client."""
        if self._client is None:
            self._client = httpx.AsyncClient(
                timeout=30.0,
                limits=httpx.Limits(
                    max_keepalive_connections=20, max_connections=50
                ),
                follow_redirects=True,
            )
            logger.debug("HTTP client initialized")

    async def close(self) -> None:
        """Close the HTTP client."""
        if self._client is not None:
            await self._client.aclose()
            self._client = None
            logger.debug("HTTP client closed")

    def _get_headers(self, additional_headers: Optional[Dict[str, str]] = None) -> Dict[str, str]:
        """
        Get request headers with user agent and cookie.

        Args:
            additional_headers: Additional headers to include

        Returns:
            Complete headers dictionary
        """
        headers = {
            "Cookie": self.settings.weibo_cookie,
            "User-Agent": self.ua.random if self.ua else "Mozilla/5.0",
            "Accept": "text/html,application/xhtml+xml,application/xml;q=0.9,*/*;q=0.8",
            "Accept-Language": "zh-CN,zh;q=0.9,en;q=0.8",
            "Accept-Encoding": "gzip, deflate, br",
            "Connection": "keep-alive",
        }

        if additional_headers:
            headers.update(additional_headers)

        return headers

    @retry(
        stop=stop_after_attempt(3),
        wait=wait_exponential(multiplier=1, min=2, max=10),
        retry=retry_if_exception_type((httpx.TimeoutException, httpx.NetworkError)),
        reraise=True,
    )
    async def get(
        self,
        url: str,
        params: Optional[Dict[str, Any]] = None,
        headers: Optional[Dict[str, str]] = None,
    ) -> httpx.Response:
        """
        Perform GET request with rate limiting and retries.

        Args:
            url: Request URL
            params: Query parameters
            headers: Additional headers

        Returns:
            HTTP response

        Raises:
            httpx.HTTPError: On HTTP errors after retries
        """
        if self._client is None:
            await self.start()

        async with self.semaphore:
            async with self.rate_limiter:
                request_headers = self._get_headers(headers)
                logger.debug(f"GET {url} with params: {params}")

                try:
                    response = await self._client.get(
                        url, params=params, headers=request_headers
                    )
                    response.raise_for_status()
                    logger.debug(f"Successfully fetched {url}")
                    return response
                except httpx.HTTPStatusError as e:
                    logger.error(f"HTTP error {e.response.status_code} for {url}: {e}")
                    raise
                except httpx.TimeoutException:
                    logger.warning(f"Timeout for {url}, retrying...")
                    raise
                except httpx.NetworkError as e:
                    logger.warning(f"Network error for {url}: {e}, retrying...")
                    raise
                except Exception as e:
                    logger.error(f"Unexpected error for {url}: {e}")
                    raise

    async def get_json(
        self,
        url: str,
        params: Optional[Dict[str, Any]] = None,
        headers: Optional[Dict[str, str]] = None,
    ) -> Dict[str, Any]:
        """
        Perform GET request and parse JSON response.

        Args:
            url: Request URL
            params: Query parameters
            headers: Additional headers

        Returns:
            Parsed JSON response

        Raises:
            httpx.HTTPError: On HTTP errors
            ValueError: On JSON parsing errors
        """
        response = await self.get(url, params=params, headers=headers)
        try:
            return response.json()
        except ValueError as e:
            logger.error(f"Failed to parse JSON from {url}: {e}")
            raise

    async def get_text(
        self,
        url: str,
        params: Optional[Dict[str, Any]] = None,
        headers: Optional[Dict[str, str]] = None,
    ) -> str:
        """
        Perform GET request and return text response.

        Args:
            url: Request URL
            params: Query parameters
            headers: Additional headers

        Returns:
            Response text

        Raises:
            httpx.HTTPError: On HTTP errors
        """
        response = await self.get(url, params=params, headers=headers)
        return response.text
