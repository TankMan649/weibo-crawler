"""Weibo user information crawler service."""

import asyncio
from datetime import datetime
from typing import List, Optional

from loguru import logger

from ..config import Settings
from ..models import WeiboUser, UserBasicInfo, UserDetailInfo
from ..utils import AsyncHTTPClient


class UserCrawlerService:
    """Service for crawling Weibo user information."""

    BASIC_INFO_URL = "https://weibo.com/ajax/profile/info"
    DETAIL_INFO_URL = "https://weibo.com/ajax/profile/detail"

    def __init__(self, settings: Settings):
        """
        Initialize user crawler service.

        Args:
            settings: Application settings
        """
        self.settings = settings
        self.http_client = AsyncHTTPClient(settings)

    async def __aenter__(self):
        """Async context manager entry."""
        await self.http_client.start()
        return self

    async def __aexit__(self, exc_type, exc_val, exc_tb):
        """Async context manager exit."""
        await self.http_client.close()

    async def get_user_basic_info(self, uid: str) -> Optional[UserBasicInfo]:
        """
        Get basic user information.

        Args:
            uid: User ID

        Returns:
            UserBasicInfo object or None if request fails
        """
        try:
            params = {"uid": uid}
            data = await self.http_client.get_json(self.BASIC_INFO_URL, params=params)

            if "data" not in data or "user" not in data["data"]:
                logger.warning(f"No user data found for UID: {uid}")
                return None

            user_data = data["data"]["user"]

            # Extract verified reason
            verified = user_data.get("verified", False)
            verified_reason = ""
            if verified:
                verified_reason = user_data.get("verified_reason", "")

            return UserBasicInfo(
                user_id=str(user_data.get("id", uid)),
                screen_name=user_data.get("screen_name", ""),
                verified=verified,
                verified_reason=verified_reason,
                followers_count=user_data.get("followers_count", 0),
                statuses_count=user_data.get("statuses_count", 0),
                gender=user_data.get("gender", ""),
                location=user_data.get("location", ""),
            )

        except Exception as e:
            logger.error(f"Error getting basic info for UID {uid}: {e}")
            return None

    async def get_user_detail_info(self, uid: str) -> Optional[UserDetailInfo]:
        """
        Get detailed user information.

        Args:
            uid: User ID

        Returns:
            UserDetailInfo object or None if request fails
        """
        try:
            params = {"uid": uid}
            data = await self.http_client.get_json(self.DETAIL_INFO_URL, params=params)

            if "data" not in data:
                logger.warning(f"No detail data found for UID: {uid}")
                return None

            detail_data = data["data"]

            # Parse created_at if present
            created_at = None
            created_at_str = detail_data.get("created_at")
            if created_at_str:
                try:
                    created_at = datetime.fromisoformat(created_at_str.replace("Z", "+00:00"))
                except (ValueError, AttributeError):
                    logger.debug(f"Could not parse created_at: {created_at_str}")

            # Get IP location, fallback to location if not available
            ip_location = detail_data.get("ip_location", detail_data.get("location", ""))

            return UserDetailInfo(
                birthday=detail_data.get("birthday"),
                created_at=created_at,
                description=detail_data.get("description", ""),
                ip_location=ip_location,
            )

        except Exception as e:
            logger.error(f"Error getting detail info for UID {uid}: {e}")
            return None

    async def get_user_info(self, uid: str) -> Optional[WeiboUser]:
        """
        Get complete user information (basic + detail).

        Args:
            uid: User ID

        Returns:
            WeiboUser object or None if request fails
        """
        logger.debug(f"Fetching user info for UID: {uid}")

        # Fetch both basic and detail info concurrently
        basic_info, detail_info = await asyncio.gather(
            self.get_user_basic_info(uid),
            self.get_user_detail_info(uid),
            return_exceptions=True,
        )

        # Handle exceptions
        if isinstance(basic_info, Exception):
            logger.error(f"Exception getting basic info for {uid}: {basic_info}")
            return None

        if not basic_info:
            return None

        if isinstance(detail_info, Exception):
            logger.warning(f"Exception getting detail info for {uid}: {detail_info}")
            detail_info = None

        user = WeiboUser.from_api_responses(basic_info, detail_info)
        logger.debug(f"Successfully fetched user info for {user.screen_name} ({uid})")
        return user

    async def get_users_info(self, uids: List[str]) -> List[WeiboUser]:
        """
        Get information for multiple users concurrently.

        Args:
            uids: List of user IDs

        Returns:
            List of WeiboUser objects (excluding failed fetches)
        """
        logger.info(f"Fetching info for {len(uids)} users")

        tasks = [self.get_user_info(uid) for uid in uids]
        results = await asyncio.gather(*tasks, return_exceptions=True)

        users = []
        for result in results:
            if isinstance(result, Exception):
                logger.error(f"Error fetching user: {result}")
                continue
            if result:
                users.append(result)

        logger.info(f"Successfully fetched {len(users)} out of {len(uids)} users")
        return users
