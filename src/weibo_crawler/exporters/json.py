"""JSON exporter."""

import json
from pathlib import Path
from typing import List

from loguru import logger

from ..models import WeiboPost, WeiboUser
from .base import BaseExporter


class JSONExporter(BaseExporter):
    """Export data to JSON format."""

    def __init__(self, output_path: Path):
        """
        Initialize JSON exporter.

        Args:
            output_path: Path to output JSON file
        """
        if output_path.suffix != ".json":
            output_path = output_path.with_suffix(".json")
        super().__init__(output_path)

    async def export_posts(self, posts: List[WeiboPost]) -> None:
        """
        Export posts to JSON.

        Args:
            posts: List of WeiboPost objects
        """
        data = [post.to_dict() for post in posts]

        with open(self.output_path, "w", encoding="utf-8") as f:
            json.dump(data, f, ensure_ascii=False, indent=2)

        logger.info(f"Exported {len(posts)} posts to {self.output_path}")

    async def export_users(self, users: List[WeiboUser]) -> None:
        """
        Export users to JSON.

        Args:
            users: List of WeiboUser objects
        """
        data = [user.to_dict() for user in users]

        with open(self.output_path, "w", encoding="utf-8") as f:
            json.dump(data, f, ensure_ascii=False, indent=2)

        logger.info(f"Exported {len(users)} users to {self.output_path}")
